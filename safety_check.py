import re
import os
import ipaddress
from typing import Tuple, Dict, Any

class SafetyChecker:
    def __init__(self, config):
        self.config = config
        self.home_dir = os.path.expanduser("~")
        self.pentest_mode = config.PENTEST_MODE
        
    def check_command(self, command: str) -> Tuple[bool, str]:
        """深度安全检查，包含渗透测试工具特定检查"""
        
        # 1. 空命令检查
        if not command or command.isspace():
            return False, "空命令"
        
        # 2. 基本危险关键词检查
        command_lower = command.lower()
        for blocked in self.config.BLOCKED_KEYWORDS:
            if blocked.lower() in command_lower:
                return False, f"检测到危险操作: {blocked}"
        
        # 3. 命令白名单检查
        if self.config.ALLOWED_COMMANDS:
            # 提取基础命令（第一个单词）
            parts = command.strip().split()
            if not parts:
                return False, "无效命令"
            
            cmd_base = parts[0]
            
            # 特殊处理管道和重定向
            if cmd_base in ["|", ">", ">>", "<", "&", ";", "&&", "||"]:
                return True, "允许的操作符"
            
            # 移除可能的路径前缀
            if '/' in cmd_base:
                cmd_base = os.path.basename(cmd_base)
            
            # 检查命令是否在白名单中
            if cmd_base not in self.config.ALLOWED_COMMANDS:
                return False, f"命令不在白名单中: {cmd_base}"
            
            # 4. 工具特定安全检查
            tool_check_result = self._check_tool_specific(cmd_base, command)
            if not tool_check_result[0]:
                return tool_check_result
        
        # 5. 目标网络检查（针对扫描/攻击工具）
        target_check = self._check_target(command)
        if not target_check[0]:
            return target_check
        
        # 6. 权限检查（针对需要特权的操作）
        privilege_check = self._check_privileges(command)
        if not privilege_check[0]:
            return privilege_check
        
        # 7. 在渗透测试模式下放宽部分限制
        if self.pentest_mode:
            # 允许更广泛的网络扫描
            if any(tool in command for tool in ["nmap", "masscan", "hping3"]):
                print("⚠️  渗透测试模式: 放宽网络扫描限制")
        
        return True, "安全检查通过"
    
    def _check_tool_specific(self, tool: str, full_command: str) -> Tuple[bool, str]:
        """检查特定工具的安全限制"""
        
        if tool in self.config.TOOL_SPECIFIC_RESTRICTIONS:
            restrictions = self.config.TOOL_SPECIFIC_RESTRICTIONS[tool]
            
            # 检查被阻止的选项
            if "blocked_options" in restrictions:
                for option in restrictions["blocked_options"]:
                    if option in full_command:
                        return False, f"{tool}: 选项 '{option}' 被阻止"
            
            # 检查被阻止的模块（针对Metasploit）
            if "blocked_modules" in restrictions:
                for module in restrictions["blocked_modules"]:
                    if module in full_command:
                        return False, f"{tool}: 模块 '{module}' 被阻止"
            
            # 检查目标限制
            if "blocked_targets" in restrictions:
                for target in restrictions["blocked_targets"]:
                    if target in full_command:
                        return False, f"{tool}: 目标 '{target}' 被阻止"
        
        return True, "工具检查通过"
    
    def _check_target(self, command: str) -> Tuple[bool, str]:
        """检查目标地址是否在允许范围内"""
        
        # 提取可能的IP地址或主机名
        ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
        ips = re.findall(ip_pattern, command)
        
        # 提取可能的CIDR表示法
        cidr_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}/\d{1,2}\b'
        cidrs = re.findall(cidr_pattern, command)
        
        all_targets = ips + cidrs
        
        for target in all_targets:
            # 检查是否在禁止列表中
            if target in self.config.FORBIDDEN_TARGETS:
                return False, f"禁止扫描的目标: {target}"
            
            # 检查是否在允许的网络中（如果是渗透测试模式）
            if not self.pentest_mode:
                # 非渗透测试模式，只允许本地扫描
                if not self._is_local_target(target):
                    return False, f"非渗透测试模式: 只允许扫描本地网络，目标 {target} 被拒绝"
            
            # 检查是否为公共IP（需要额外确认）
            if self._is_public_ip(target) and not self.pentest_mode:
                print(f"⚠️  警告: 尝试扫描公共IP {target}")
                # 这里可以添加额外的确认逻辑
        
        return True, "目标检查通过"
    
    def _is_local_target(self, target: str) -> bool:
        """检查目标是否为本地网络"""
        try:
            # 处理CIDR表示法
            if '/' in target:
                network = ipaddress.ip_network(target, strict=False)
                return network.is_private
            else:
                ip = ipaddress.ip_address(target)
                return ip.is_private
        except:
            # 如果不是IP地址，可能是主机名
            return target in ["localhost", "127.0.0.1", "::1"]
    
    def _is_public_ip(self, target: str) -> bool:
        """检查目标是否为公共IP"""
        try:
            if '/' in target:
                network = ipaddress.ip_network(target, strict=False)
                return not network.is_private
            else:
                ip = ipaddress.ip_address(target)
                return not ip.is_private
        except:
            return False
    
    def _check_privileges(self, command: str) -> Tuple[bool, str]:
        """检查是否需要特权以及是否允许"""
        
        # 需要特权的命令模式
        privileged_patterns = [
            #r"nmap.*-sS",      # SYN扫描需要特权
            #r"nmap.*-O",       # OS检测需要特权
            #r"tcpdump",        # 抓包需要特权
            #r"airmon-ng",      # 监控模式需要特权
            #r"arpspoof",       # ARP欺骗需要特权
            #r"ettercap",       # 中间人攻击需要特权
        ]
        
        for pattern in privileged_patterns:
            if re.search(pattern, command, re.IGNORECASE):
                if os.geteuid() != 0:
                    return False, f"此操作需要root权限: {pattern}"
        
        return True, "权限检查通过"
    
    def sanitize_output(self, output: str) -> str:
        """清理和限制输出"""
        if not output:
            return ""
        
        # 移除可能敏感的信息
        sensitive_patterns = [
            (r"password\s*[:=]\s*\S+", "password: [REDACTED]"),
            (r"apikey\s*[:=]\s*\S+", "apikey: [REDACTED]"),
            (r"token\s*[:=]\s*\S+", "token: [REDACTED]"),
            (r"api[_-]?key\s*[:=]\s*\S+", "api_key: [REDACTED]"),
            (r"ssh[_-]?key\s*[:=]\s*\S+", "ssh_key: [REDACTED]"),
            (r"secret\s*[:=]\s*\S+", "secret: [REDACTED]"),
            
            # 渗透测试中常见的敏感信息
            (r"USERNAME\s*[:=]\s*\S+", "USERNAME: [REDACTED]"),
            (r"PASSWORD\s*[:=]\s*\S+", "PASSWORD: [REDACTED]"),
            (r"hash\s*[:=]\s*\S+", "hash: [REDACTED]"),
            (r"cookie\s*[:=]\s*\S+", "cookie: [REDACTED]"),
            (r"session[_-]?id\s*[:=]\s*\S+", "session_id: [REDACTED]"),
        ]
        
        for pattern, replacement in sensitive_patterns:
            output = re.sub(pattern, replacement, output, flags=re.IGNORECASE)
        
        # 限制输出长度
        if len(output) > self.config.MAX_OUTPUT_LENGTH:
            output = output[:self.config.MAX_OUTPUT_LENGTH] + "\n...(输出截断)"
        
        return output
    
    def set_pentest_mode(self, enabled: bool):
        """设置渗透测试模式"""
        self.pentest_mode = enabled
