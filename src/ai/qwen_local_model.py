# -*- coding: utf-8 -*-
"""
本地AI模型集成
集成Qwen模型进行智能问答，支持本地化和量化
"""

import time
import logging
import torch
from typing import Optional, List, Dict, Any, Union, Tuple
from dataclasses import dataclass
from pathlib import Path
import gc

from transformers import (
    AutoTokenizer, AutoModelForCausalLM, 
    BitsAndBytesConfig, GenerationConfig
)
from transformers.modeling_utils import PreTrainedModel
from transformers.tokenization_utils_base import PreTrainedTokenizerBase

from ..core.exceptions import AIException, ResourceException
from ..core.config_manager import AIConfig


@dataclass
class ModelInfo:
    """模型信息"""
    name: str
    size: str
    quantization: str
    device: str
    memory_usage: float = 0.0
    load_time: float = 0.0


@dataclass
class GenerationResult:
    """生成结果"""
    answer: str
    confidence: float
    processing_time: float
    tokens_generated: int
    model_name: str
    full_response: str = ""


class QwenLocalModel:
    """Qwen本地模型类"""
    
    def __init__(self, config: AIConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 模型组件
        self.model: Optional[PreTrainedModel] = None
        self.tokenizer: Optional[PreTrainedTokenizerBase] = None
        self.generation_config: Optional[GenerationConfig] = None
        
        # 模型状态
        self._loaded = False
        self._model_info: Optional[ModelInfo] = None
        self._device: Optional[str] = None
        
        # 性能统计
        self._stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "average_response_time": 0.0,
            "total_tokens_generated": 0
        }
        
        # 提示词模板
        self._prompt_templates = {
            "question_answering": """
你是一个智能答题助手，请根据提供的题目选择最合适的答案。

题目：{question}
选项：
{options}

请分析题目并选择正确答案，然后简要解释原因。

答案：""",
            
            "judgment_question": """
请判断以下陈述是否正确：

陈述：{statement}

请回答"正确"或"错误"，并简要说明理由。

答案：""",
            
            "explanation": """
请解释以下概念或问题：

{content}

请提供清晰、准确的解释。

解释：""",
            
            "multiple_choice": """
这是一个多项选择题，请选择所有正确的答案：

题目：{question}
选项：
{options}

请选择所有正确答案。

答案："""
        }
    
    def load_model(self, force_reload: bool = False) -> bool:
        """
        加载AI模型，支持多层次错误处理与降级
        
        Args:
            force_reload: 是否强制重新加载
            
        Returns:
            bool: 是否成功加载
        """
        try:
            if self._loaded and not force_reload:
                self.logger.info("模型已加载，跳过重新加载")
                return True
            
            start_time = time.time()
            self.logger.info(f"正在加载模型: {self.config.model_name}")
            
            # 1. 确定设备
            self._device = self._determine_device()
            self.logger.info(f"使用设备: {self._device}")
            
            # 2. 加载分词器
            try:
                self.logger.info("加载分词器...")
                self.tokenizer = AutoTokenizer.from_pretrained(
                    self.config.model_name,
                    cache_dir=self.config.cache_dir,
                    trust_remote_code=True
                )
            except Exception as e:
                self.logger.error(f"分词器加载失败: {e}")
                self.tokenizer = None
            
            # 3. 配置量化（如果需要）
            quantization_config = None
            if self.config.use_quantization:
                try:
                    quantization_config = self._setup_quantization()
                except Exception as e:
                    self.logger.warning(f"量化配置失败: {e}，将尝试无量化加载")
                    quantization_config = None
            
            # 4. 加载模型（多层次降级）
            self.logger.info("加载模型...")
            model_load_success = False
            
            try:
                model_kwargs = {
                    "cache_dir": self.config.cache_dir,
                    "trust_remote_code": True,
                    "device_map": "auto" if self._device == "auto" else None,
                    "torch_dtype": torch.float16 if self._device != "cpu" else torch.float32
                }
                
                if quantization_config:
                    model_kwargs["quantization_config"] = quantization_config
                    self.logger.info(f"使用{self.config.quantization_bits}位量化")
                
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.config.model_name,
                    **model_kwargs
                )
                model_load_success = True
                self.logger.info("模型加载成功")
                
            except (RuntimeError, AssertionError) as e:
                self.logger.warning(f"标准配置加载失败: {e}，尝试 CPU 降级...")
                try:
                    model_kwargs = {
                        "cache_dir": self.config.cache_dir,
                        "trust_remote_code": True,
                        "device_map": None,
                        "torch_dtype": torch.float32
                    }
                    self.model = AutoModelForCausalLM.from_pretrained(
                        self.config.model_name,
                        **model_kwargs
                    )
                    self.model = self.model.to("cpu")
                    self._device = "cpu"
                    model_load_success = True
                    self.logger.info("模型加载成功（CPU 降级）")
                except Exception as cpu_e:
                    self.logger.error(f"CPU 降级也失败: {cpu_e}")
            
            if not model_load_success:
                self.logger.error("模型加载完全失败")
                self._loaded = False
                self.model = None
                return False
            
            # 5. 设置设备（如果不是auto）
            try:
                if self._device != "auto" and not quantization_config:
                    self.model = self.model.to(self._device)
            except Exception as e:
                self.logger.warning(f"设置设备失败: {e}")
            
            # 6. 配置生成参数
            try:
                self._setup_generation_config()
            except Exception as e:
                self.logger.warning(f"生成参数配置失败: {e}")
            
            # 7. 更新模型信息
            load_time = time.time() - start_time
            try:
                self._model_info = ModelInfo(
                    name=self.config.model_name,
                    size=self._get_model_size(),
                    quantization=f"{self.config.quantization_bits}bit" if self.config.use_quantization else "none",
                    device=self._device,
                    load_time=load_time,
                    memory_usage=self._get_memory_usage()
                )
            except Exception as e:
                self.logger.warning(f"获取模型信息失败: {e}")
                self._model_info = None
            
            self._loaded = True
            self.logger.info(f"模型加载完成，用时: {load_time:.2f}秒")
            if self._model_info:
                self.logger.info(f"模型信息: {self._model_info}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"模型加载过程异常: {e}")
            import traceback
            self.logger.debug(f"堆栈: {traceback.format_exc()}")
            self._loaded = False
            return False
    
    def _determine_device(self) -> str:
        """确定使用的设备"""
        try:
            if self.config.device == "auto":
                # 检查CUDA可用性
                if torch.cuda.is_available():
                    gpu_count = torch.cuda.device_count()
                    self.logger.info(f"检测到{gpu_count}个GPU")
                    
                    # 检查GPU内存
                    for i in range(gpu_count):
                        gpu_props = torch.cuda.get_device_properties(i)
                        memory_gb = gpu_props.total_memory / (1024**3)
                        self.logger.info(f"GPU {i}: {gpu_props.name}, 内存: {memory_gb:.1f}GB")
                        
                        # 如果GPU内存足够，使用GPU
                        if memory_gb >= 4:  # 至少需要4GB内存
                            return f"cuda:{i}"
                    
                    # 如果GPU内存不足但可用，使用CPU
                    return "cpu"
                else:
                    return "cpu"
            else:
                return self.config.device
                
        except Exception as e:
            self.logger.warning(f"设备检测失败: {e}, 使用CPU")
            return "cpu"
    
    def _setup_quantization(self) -> Optional[BitsAndBytesConfig]:
        """设置量化配置"""
        try:
            if self.config.quantization_bits == 4:
                return BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_compute_dtype=torch.float16,
                    bnb_4bit_use_double_quant=True,
                    bnb_4bit_quant_type="nf4"
                )
            elif self.config.quantization_bits == 8:
                return BitsAndBytesConfig(
                    load_in_8bit=True,
                    llm_int8_threshold=6.0,
                    llm_int8_has_fp16_weight=False
                )
            else:
                self.logger.warning(f"不支持的量化位数: {self.config.quantization_bits}")
                return None
                
        except Exception as e:
            self.logger.error(f"量化配置失败: {e}")
            return None
    
    def _setup_generation_config(self):
        """设置生成配置"""
        try:
            self.generation_config = GenerationConfig(
                max_new_tokens=self.config.max_length,
                temperature=self.config.temperature,
                top_p=self.config.top_p,
                do_sample=True,
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
                repetition_penalty=1.1,
                length_penalty=1.0,
                early_stopping=True,
                no_repeat_ngram_size=2
            )
            
        except Exception as e:
            self.logger.error(f"生成配置失败: {e}")
            raise AIException(f"生成配置失败: {e}")
    
    def generate_answer(self, question: str, options: Optional[List[str]] = None, 
                       question_type: str = "single_choice") -> GenerationResult:
        """
        生成答案
        
        Args:
            question: 问题文本
            options: 选项列表
            question_type: 问题类型
            
        Returns:
            GenerationResult对象
        """
        start_time = time.time()
        self._stats["total_requests"] += 1
        
        try:
            if not self._loaded:
                raise AIException("模型未加载")
            
            # 构建提示词
            prompt = self._build_prompt(question, options, question_type)
            
            self.logger.debug(f"生成的提示词: {prompt[:200]}...")
            
            # 编码输入
            inputs = self.tokenizer.encode(prompt, return_tensors="pt")
            
            if self._device != "auto" and not self.config.use_quantization:
                inputs = inputs.to(self._device)
            
            # 生成回答
            with torch.no_grad():
                outputs = self.model.generate(
                    inputs,
                    generation_config=self.generation_config,
                    return_dict_in_generate=True,
                    output_scores=True
                )
            
            # 解码输出
            generated_tokens = outputs.sequences[0][len(inputs[0]):]
            answer = self.tokenizer.decode(generated_tokens, skip_special_tokens=True)
            
            # 计算置信度
            confidence = self._calculate_confidence(outputs.scores, generated_tokens)
            
            # 处理回答
            processed_answer = self._process_answer(answer, question_type)
            
            # 计算统计信息
            processing_time = time.time() - start_time
            tokens_generated = len(generated_tokens)
            
            # 更新统计
            self._stats["successful_requests"] += 1
            self._stats["total_tokens_generated"] += tokens_generated
            self._update_average_response_time(processing_time)
            
            result = GenerationResult(
                answer=processed_answer,
                confidence=confidence,
                processing_time=processing_time,
                tokens_generated=tokens_generated,
                model_name=self.config.model_name,
                full_response=answer
            )
            
            self.logger.info(f"答案生成完成: 长度={len(processed_answer)}, 置信度={confidence:.3f}, 用时={processing_time:.2f}秒")
            
            return result
            
        except torch.cuda.OutOfMemoryError:
            self.logger.error("GPU内存不足")
            self._stats["failed_requests"] += 1
            self._cleanup_memory()
            return self._get_fallback_result("GPU内存不足，请稍后重试", start_time)
            
        except Exception as e:
            self.logger.error(f"答案生成失败: {e}")
            self._stats["failed_requests"] += 1
            return self._get_fallback_result("答案生成失败，请重试", start_time)
    
    def _build_prompt(self, question: str, options: Optional[List[str]], question_type: str) -> str:
        """构建提示词"""
        try:
            if question_type == "judgment":
                template = self._prompt_templates["judgment_question"]
                return template.format(statement=question)
            
            elif question_type == "multiple_choice":
                template = self._prompt_templates["multiple_choice"]
                options_text = "\n".join(options) if options else "无选项"
                return template.format(question=question, options=options_text)
            
            else:  # single_choice
                template = self._prompt_templates["question_answering"]
                options_text = "\n".join(options) if options else "无选项"
                return template.format(question=question, options=options_text)
                
        except Exception as e:
            self.logger.error(f"构建提示词失败: {e}")
            return f"问题：{question}\n请回答："
    
    def _calculate_confidence(self, scores: List[torch.Tensor], tokens: torch.Tensor) -> float:
        """计算置信度"""
        try:
            if not scores or len(tokens) == 0:
                return 0.5
            
            # 计算每个token的概率
            token_probs = []
            for i, token_id in enumerate(tokens):
                if i < len(scores):
                    probs = torch.softmax(scores[i], dim=-1)
                    token_prob = probs[0, token_id].item()
                    token_probs.append(token_prob)
            
            # 返回平均概率作为置信度
            if token_probs:
                return sum(token_probs) / len(token_probs)
            else:
                return 0.5
                
        except Exception as e:
            self.logger.error(f"计算置信度失败: {e}")
            return 0.5
    
    def _process_answer(self, answer: str, question_type: str) -> str:
        """处理生成的答案"""
        try:
            # 移除前后空白
            answer = answer.strip()
            
            # 移除可能的重复内容
            if "答案：" in answer:
                answer = answer.split("答案：")[-1].strip()
            
            # 限制答案长度
            max_length = 500 if question_type == "explanation" else 200
            if len(answer) > max_length:
                answer = answer[:max_length] + "..."
            
            return answer
            
        except Exception as e:
            self.logger.error(f"处理答案失败: {e}")
            return answer
    
    def _get_fallback_result(self, error_message: str, start_time: float) -> GenerationResult:
        """获取回退结果"""
        processing_time = time.time() - start_time
        return GenerationResult(
            answer=error_message,
            confidence=0.0,
            processing_time=processing_time,
            tokens_generated=0,
            model_name=self.config.model_name
        )
    
    def _update_average_response_time(self, response_time: float):
        """更新平均响应时间"""
        if self._stats["successful_requests"] == 1:
            self._stats["average_response_time"] = response_time
        else:
            current_avg = self._stats["average_response_time"]
            n = self._stats["successful_requests"] - 1
            self._stats["average_response_time"] = (current_avg * n + response_time) / (n + 1)
    
    def _cleanup_memory(self):
        """清理内存"""
        try:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            gc.collect()
            self.logger.debug("内存已清理")
        except Exception as e:
            self.logger.error(f"内存清理失败: {e}")
    
    def _get_model_size(self) -> str:
        """获取模型大小"""
        try:
            if self.model:
                param_count = sum(p.numel() for p in self.model.parameters())
                return f"{param_count / 1e9:.1f}B"
            return "unknown"
        except Exception:
            return "unknown"
    
    def _get_memory_usage(self) -> float:
        """获取内存使用量(GB)"""
        try:
            if torch.cuda.is_available():
                return torch.cuda.memory_allocated() / (1024**3)
            return 0.0
        except Exception:
            return 0.0
    
    def unload_model(self):
        """卸载模型以释放内存"""
        try:
            if self.model:
                del self.model
                self.model = None
            
            if self.tokenizer:
                del self.tokenizer
                self.tokenizer = None
            
            self._cleanup_memory()
            self._loaded = False
            self.logger.info("模型已卸载")
            
        except Exception as e:
            self.logger.error(f"卸载模型失败: {e}")
    
    def is_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self._loaded
    
    def get_model_info(self) -> Optional[ModelInfo]:
        """获取模型信息"""
        return self._model_info
    
    def get_stats(self) -> Dict[str, Any]:
        """获取使用统计"""
        return self._stats.copy()
    
    def test_model(self, test_question: str = "中国的首都是哪里？") -> Dict[str, Any]:
        """
        测试模型功能
        
        Args:
            test_question: 测试问题
            
        Returns:
            测试结果
        """
        try:
            if not self._loaded and not self.load_model():
                return {
                    "success": False,
                    "error": "模型加载失败",
                    "model_info": None
                }
            
            # 执行测试
            result = self.generate_answer(test_question, ["北京", "上海", "广州", "深圳"])
            
            test_result = {
                "success": len(result.answer) > 0,
                "test_answer": result.answer,
                "confidence": result.confidence,
                "processing_time": result.processing_time,
                "model_info": self._model_info,
                "stats": self._stats
            }
            
            self.logger.info(f"模型测试完成: 成功={test_result['success']}")
            return test_result
            
        except Exception as e:
            self.logger.error(f"模型测试失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "model_info": self._model_info
            }
    
    def batch_generate(self, questions: List[Dict[str, Any]]) -> List[GenerationResult]:
        """
        批量生成答案
        
        Args:
            questions: 问题列表，每个问题包含question, options, type
            
        Returns:
            GenerationResult列表
        """
        results = []
        
        for i, question_data in enumerate(questions):
            try:
                self.logger.debug(f"批量生成进度: {i+1}/{len(questions)}")
                
                result = self.generate_answer(
                    question=question_data.get("question", ""),
                    options=question_data.get("options"),
                    question_type=question_data.get("type", "single_choice")
                )
                
                results.append(result)
                
            except Exception as e:
                self.logger.error(f"批量生成中第{i}个问题失败: {e}")
                results.append(self._get_fallback_result(f"生成失败: {e}", time.time()))
        
        return results