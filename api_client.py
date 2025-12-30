#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import json
from typing import Optional, List, Dict, Any

class DeepSeekClient:
    def __init__(self, config):
        self.config = config
        self.headers = {
            "Authorization": f"Bearer {config.API_KEY}",
            "Content-Type": "application/json"
        }
    
    def generate_command(self, user_input: str) -> Optional[str]:
        """调用 DeepSeek API 生成命令"""
        
        prompt = f"""你是一个专业的 Linux 命令行助手。请将用户的自然语言需求转换为准确、安全的 Linux 命令。

规则：
1. 只返回命令本身，不要任何解释、注释或代码块
2. 优先使用安全的命令选项
3. 如果需求模糊，给出最可能的命令
4. 避免使用危险命令如 rm -rf
5. 考虑当前目录上下文
6. 使用英文命令和参数（命令本身必须是英文）
7. 保持简洁 - 只返回一行命令
8. 如果无法生成命令，返回 "ERROR"

示例：
用户：扫描192.168.1.1的常用端口
你：nmap -sV -p 1-1024 192.168.1.1

用户：查看当前目录文件
你：ls -la

用户：检查磁盘使用情况
你：df -h

用户：{user_input}

请直接返回命令："""
        
        data = {
            "model": self.config.MODEL,
            "messages": [
                {
                    "role": "system", 
                    "content": "你是一个 Linux 命令行专家，专门将自然语言转换为安全、高效的命令行指令。只返回命令，不要解释。命令本身使用英文。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.1,
            "max_tokens": 100,  # 减少token数，避免多余内容
            "stream": False
        }
        
        try:
            response = requests.post(
                self.config.API_URL,
                headers=self.headers,
                json=data,
                timeout=30
            )
            
            if response.status_code != 200:
                # 使用ASCII安全输出
                print(f"API 错误: {response.status_code}")
                return None
                
            response.raise_for_status()
            result = response.json()
            
            command = result["choices"][0]["message"]["content"].strip()
            command = self._clean_command(command)
            
            # 检查是否是错误响应
            if not command or command.upper() in ["ERROR", "抱歉", "无法", "不能", "不明白"]:
                return None
                
            # 确保命令是有效的命令行
            if command and not self._is_valid_command(command):
                return None
                
            return command
            
        except requests.exceptions.RequestException as e:
            # 使用ASCII安全输出
            error_msg = self._safe_encode(str(e))
            print(f"网络错误: {error_msg}")
            return None
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            error_msg = self._safe_encode(str(e))
            print(f"解析错误: {error_msg}")
            return None
    
    def _clean_command(self, command: str) -> str:
        """清理命令中的多余字符"""
        if not command:
            return ""
            
        # 移除代码块标记
        command = command.replace("```bash", "").replace("```sh", "").replace("```", "")
        command = command.replace("`", "")
        
        # 移除常见前缀
        prefixes = ["命令：", "CMD：", "$ ", "# ", "> ", "command: ", "cmd: ", "Command: "]
        for prefix in prefixes:
            if command.startswith(prefix):
                command = command[len(prefix):]
        
        # 只取第一行
        lines = command.split('\n')
        clean_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith(('抱歉', '请问', '你需要', '我建议', 'Error:', '错误:')):
                clean_lines.append(line)
        
        # 返回第一行有效的命令
        if clean_lines:
            command = clean_lines[0].strip()
        else:
            command = ""
            
        return command
    
    def _is_valid_command(self, command: str) -> bool:
        """检查命令是否有效"""
        if not command:
            return False
            
        # 检查是否包含中文字符（命令部分不应有中文）
        import re
        # 命令的基本检查：以字母开头，不包含特殊中文字符
        if re.search(r'^[a-zA-Z]', command):
            return True
        return False
    
    def _safe_encode(self, text: str) -> str:
        """安全编码，避免编码错误"""
        try:
            # 尝试UTF-8编码
            return text
        except:
            # 如果失败，使用ASCII安全版本
            return ''.join(c if ord(c) < 128 else '?' for c in text)
    
    def explain_output(self, command: str, output: str, is_error: bool = False) -> Optional[str]:
        """解释命令的输出结果"""
        
        # 如果输出很短或为空，不解释
        if not output or len(output.strip()) < 10:
            return None
            
        # 确保输出是字符串
        if not isinstance(output, str):
            output = str(output)
            
        # 截断过长的输出
        output_preview = output[:500] + ("..." if len(output) > 500 else "")
        
        if is_error:
            prompt = f"""命令执行出现错误，请分析原因并提供解决方案：

命令：{command}
错误输出：{output_preview}

请按以下格式回复：
# 错误分析
[简要说明错误性质]

# 可能原因
• 原因1
• 原因2

# 解决方案
✅ 建议1
✅ 建议2

# 注意事项
💡 相关提示

请保持回答简洁，每点不超过15字。"""
        else:
            prompt = f"""命令执行成功，请分析输出结果：

命令：{command}
输出结果：{output_preview}

请按以下格式回复：
# 结果总结
[一句话总结执行结果]

# 关键信息
🔹 重要发现1
🔹 重要发现2

# 后续建议
💡 建议1
💡 建议2

请保持回答简洁，每点不超过20字。"""
        
        data = {
            "model": self.config.MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "你是一个系统分析专家，擅长用结构化、简洁的语言分析命令执行结果。请使用#标题、🔹列表项、✅解决方案、💡提示等标记。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 300,
            "stream": False
        }
        
        try:
            response = requests.post(
                self.config.API_URL,
                headers=self.headers,
                json=data,
                timeout=20
            )
            
            if response.status_code != 200:
                return None
                
            response.raise_for_status()
            result = response.json()
            
            explanation = result["choices"][0]["message"]["content"].strip()
            return explanation
            
        except Exception as e:
            # 静默失败，不打印错误
            return None
    
    def get_available_models(self) -> Optional[List[str]]:
        """获取可用的模型列表"""
        try:
            response = requests.get(
                "https://api.deepseek.com/v1/models",
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()
            models_data = response.json().get("data", [])
            return [model.get("id") for model in models_data if model.get("id")]
        except:
            return None
