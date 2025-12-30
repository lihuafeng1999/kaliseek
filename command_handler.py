import subprocess
import shlex
from typing import Tuple, Optional, Union, BinaryIO

class CommandHandler:
    def __init__(self, safety_checker, ai_client):
        self.safety_checker = safety_checker
        self.ai_client = ai_client
    
    def execute_command(self, command: str) -> Tuple[str, str, Optional[str]]:
        """
        执行命令并返回结果
        
        Returns:
            tuple: (stdout, stderr, post_explanation)
        """
        
        # 安全检查
        is_safe, message = self.safety_checker.check_command(command)
        if not is_safe:
            return "", message, None
        
        # 直接执行，不确认
        print(f"⚡ 执行: {command}")
        
        # 检查是否是输出到文件的命令（如msfvenom > file）
        is_output_to_file = ">" in command and not command.strip().endswith(">")
        
        if is_output_to_file:
            return self._execute_with_file_output(command)
        
        # 执行命令
        try:
            args = shlex.split(command)
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                timeout=500,
                shell=False
            )
            
            stdout = self.safety_checker.sanitize_output(result.stdout)
            stderr = self.safety_checker.sanitize_output(result.stderr)
            
            # 检查特定错误信息
            if stderr and self._is_permission_error(stderr):
                suggestion = self._get_permission_solution(command, stderr)
                stderr = f"{stderr}\n\n🔧 解决方案:\n{suggestion}"
            
            # 执行后解释输出（仅在需要时）
            post_explanation = None
            if self.ai_client:
                # 只在输出有意义时才解释
                if stderr and len(stderr.strip()) > 20:  # 错误信息较长时才解释
                    post_explanation = self.ai_client.explain_output(command, stderr, is_error=True)
                elif stdout and len(stdout.strip()) > 50:  # 正常输出较长时才解释
                    post_explanation = self.ai_client.explain_output(command, stdout, is_error=False)
            
            return stdout, stderr, post_explanation
            
        except subprocess.TimeoutExpired:
            error_msg = "命令执行超时"
            return "", error_msg, None
        except FileNotFoundError:
            error_msg = f"命令未找到: {command.split()[0]}"
            suggestion = self._get_missing_command_solution(command.split()[0])
            return "", f"{error_msg}\n{suggestion}", None
        except PermissionError:
            error_msg = f"权限不足，无法执行: {command}"
            suggestion = self._get_permission_solution(command, error_msg)
            return "", f"{error_msg}\n{suggestion}", None
        except UnicodeDecodeError as e:
            # 处理二进制输出解码错误
            error_msg = f"输出包含非文本数据（可能是二进制文件）: {e}"
            return "", error_msg, None
        except Exception as e:
            error_msg = f"执行错误: {e}"
            return "", error_msg, None
    
    def _execute_with_file_output(self, command: str) -> Tuple[str, str, Optional[str]]:
        """执行输出到文件的命令（如msfvenom > payload.exe）"""
        import os
        
        try:
            # 分割命令和重定向
            parts = command.split('>')
            cmd_part = parts[0].strip()
            file_part = parts[1].strip() if len(parts) > 1 else ""
            
            # 处理可能的追加模式 (>>)
            if '>>' in command:
                parts = command.split('>>')
                cmd_part = parts[0].strip()
                file_part = parts[1].strip() if len(parts) > 1 else ""
                append_mode = True
            else:
                append_mode = False
            
            # 执行命令，捕获二进制输出
            args = shlex.split(cmd_part)
            result = subprocess.run(
                args,
                capture_output=True,
                timeout=30,
                shell=False
            )
            
            stdout_text = ""
            stderr_text = result.stderr.decode('utf-8', errors='ignore')
            
            # 如果有文件路径，写入文件
            if file_part:
                try:
                    mode = 'ab' if append_mode else 'wb'
                    with open(file_part, mode) as f:
                        f.write(result.stdout)
                    
                    file_size = os.path.getsize(file_part) if os.path.exists(file_part) else 0
                    stdout_text = f"✅ 文件已生成: {file_part}\n📦 文件大小: {file_size} 字节"
                    
                    # 如果是可执行文件，添加权限信息
                    if file_part.endswith(('.exe', '.elf', '.bin')):
                        stdout_text += f"\n🔒 文件权限: {oct(os.stat(file_part).st_mode & 0o777)}"
                    
                except Exception as e:
                    stderr_text += f"\n❌ 写入文件失败: {e}"
            
            # 如果没有指定文件，尝试解码输出
            elif result.stdout:
                try:
                    stdout_text = result.stdout.decode('utf-8', errors='ignore')[:500]
                    if len(stdout_text) >= 500:
                        stdout_text += "\n... (输出被截断)"
                except:
                    stdout_text = "⚠️  命令输出了二进制数据，未指定输出文件"
            
            # 解释输出
            post_explanation = None
            if self.ai_client and (stderr_text or stdout_text):
                explanation_input = f"{stdout_text}\n{stderr_text}"
                if explanation_input.strip():
                    post_explanation = self.ai_client.explain_output(command, explanation_input, is_error=bool(stderr_text))
            
            return stdout_text, stderr_text, post_explanation
            
        except subprocess.TimeoutExpired:
            error_msg = "命令执行超时"
            return "", error_msg, None
        except FileNotFoundError:
            error_msg = f"命令未找到: {cmd_part.split()[0]}"
            return "", error_msg, None
        except PermissionError:
            error_msg = f"权限不足，无法执行或写入文件"
            return "", error_msg, None
        except Exception as e:
            error_msg = f"执行错误: {e}"
            return "", error_msg, None
    
   
