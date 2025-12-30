#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import locale
import argparse
import time
import re
from config import Config
from safety_check import SafetyChecker
from api_client import DeepSeekClient
from command_handler import CommandHandler

# 强制设置环境编码
os.environ['PYTHONIOENCODING'] = 'utf-8'

# 设置标准输出的编码
if sys.stdout.encoding != 'UTF-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        # Python 3.6 兼容
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 设置本地编码
try:
    locale.setlocale(locale.LC_ALL, 'en_US.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_ALL, 'C.UTF-8')
    except:
        pass

class Color:
    """颜色定义类"""
    # 基本颜色
    RED = '\033[1;31m'
    GREEN = '\033[1;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[1;34m'
    MAGENTA = '\033[1;35m'
    CYAN = '\033[1;36m'
    WHITE = '\033[1;37m'
    
    # 特殊颜色 - 用于解释文本
    EXPLAIN_TITLE = '\033[1;95m'      # 亮洋红色 - 解释标题
    EXPLAIN_BODY = '\033[0;96m'       # 亮青色 - 解释正文
    EXPLAIN_TIP = '\033[1;93m'        # 亮黄色 - 提示/建议
    EXPLAIN_WARNING = '\033[1;91m'    # 亮红色 - 警告
    EXPLAIN_SUCCESS = '\033[1;92m'    # 亮绿色 - 成功/正确
    
    # 背景色
    BG_BLUE = '\033[44m'
    BG_CYAN = '\033[46m'
    BG_YELLOW = '\033[43m'
    
    # 样式
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    BLINK = '\033[5m'
    
    # 重置
    RESET = '\033[0m'
    
    @staticmethod
    def colorize(text: str, color_code: str) -> str:
        """给文本添加颜色"""
        return f"{color_code}{text}{Color.RESET}"
    
    @staticmethod
    def print_explanation(explanation: str, explanation_type: str = "normal"):
        """彩色打印解释文本"""
        if not explanation:
            return
        
        try:
            lines = explanation.strip().split('\n')
            
            # 根据解释类型设置不同的颜色方案
            if explanation_type == "error":
                title_color = Color.EXPLAIN_WARNING
                body_color = Color.EXPLAIN_BODY
                border_color = Color.RED
            elif explanation_type == "success":
                title_color = Color.EXPLAIN_SUCCESS
                body_color = Color.EXPLAIN_BODY
                border_color = Color.GREEN
            elif explanation_type == "tip":
                title_color = Color.EXPLAIN_TIP
                body_color = Color.EXPLAIN_BODY
                border_color = Color.YELLOW
            else:
                title_color = Color.EXPLAIN_TITLE
                body_color = Color.EXPLAIN_BODY
                border_color = Color.CYAN
            
            # 创建边框
            border = "═" * 60
            
            # 打印上边框
            safe_print(f"\n{border_color}{border}{Color.RESET}")
            
            # 处理每一行
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                    
                # 检测行类型并应用相应颜色
                if i == 0:  # 第一行作为标题
                    colored_line = Color.colorize(f"💡 {line}", title_color)
                elif line.startswith(("✅", "✔", "✓", "正确", "成功")):
                    colored_line = Color.colorize(f"    {line}", Color.EXPLAIN_SUCCESS)
                elif line.startswith(("❌", "✗", "×", "错误", "失败", "警告")):
                    colored_line = Color.colorize(f"    {line}", Color.EXPLAIN_WARNING)
                elif line.startswith(("🔹", "•", "○", "→", "➤")):
                    colored_line = Color.colorize(f"    {line}", Color.CYAN)
                elif line.startswith(("💡", "提示", "建议", "注意")):
                    colored_line = Color.colorize(f"    {line}", Color.EXPLAIN_TIP)
                elif ":" in line and len(line.split(":")[0]) < 20:  # 键值对格式
                    parts = line.split(":", 1)
                    colored_line = f"{Color.YELLOW}{parts[0]}:{Color.RESET}{Color.EXPLAIN_BODY}{parts[1]}{Color.RESET}"
                elif line.startswith("# "):  # Markdown标题
                    colored_line = Color.colorize(line[2:], title_color + Color.BOLD)
                elif line.startswith("## "):  # Markdown二级标题
                    colored_line = Color.colorize(line[3:], Color.CYAN + Color.BOLD)
                elif line.startswith("### "):  # Markdown三级标题
                    colored_line = Color.colorize(line[4:], Color.BLUE + Color.BOLD)
                else:
                    colored_line = Color.colorize(f"    {line}", body_color)
                
                safe_print(colored_line)
            
            # 打印下边框
            safe_print(f"{border_color}{border}{Color.RESET}")
        except Exception:
            # 如果出现错误，使用简单方式输出
            safe_print("\n💡 解释:")
            safe_print("═" * 40)
            for line in explanation.strip().split('\n'):
                if line.strip():
                    safe_print(f"  {line}")


# 创建无颜色版本
class NoColor:
    """无颜色版本，用于 --no-color 参数"""
    RED = ''
    GREEN = ''
    YELLOW = ''
    BLUE = ''
    MAGENTA = ''
    CYAN = ''
    WHITE = ''
    EXPLAIN_TITLE = ''
    EXPLAIN_BODY = ''
    EXPLAIN_TIP = ''
    EXPLAIN_WARNING = ''
    EXPLAIN_SUCCESS = ''
    BG_BLUE = ''
    BG_CYAN = ''
    BG_YELLOW = ''
    BOLD = ''
    UNDERLINE = ''
    BLINK = ''
    RESET = ''
    
    @staticmethod
    def colorize(text: str, color_code: str) -> str:
        """给文本添加颜色（实际不添加）"""
        return text
    
    @staticmethod
    def print_explanation(explanation: str, explanation_type: str = "normal"):
        """打印解释文本（无颜色）"""
        if not explanation:
            return
        
        safe_print("\n💡 解释:")
        safe_print("-" * 40)
        for line in explanation.strip().split('\n'):
            if line.strip():
                safe_print(f"  {line}")

def safe_print(text, color_class=None):
    """安全打印函数，处理编码问题"""
    try:
        print(text)
    except UnicodeEncodeError:
        try:
            # 尝试UTF-8编码输出
            if isinstance(text, str):
                encoded = text.encode('utf-8', errors='replace').decode('utf-8')
                print(encoded)
            else:
                print(str(text).encode('utf-8', errors='replace').decode('utf-8'))
        except:
            # 最后尝试ASCII安全版本
            try:
                safe_text = ''.join(c if ord(c) < 128 else '?' for c in str(text))
                print(safe_text)
            except:
                print("[无法显示的内容]")

def setup_argparse():
    """设置命令行参数"""
    parser = argparse.ArgumentParser(description="智能命令行助手")
    parser.add_argument("--no-explain", action="store_true", help="跳过输出解释")
    parser.add_argument("--no-color", action="store_true", help="禁用彩色输出")
    parser.add_argument("--model", type=str, help="指定使用的模型")
    parser.add_argument("--safe-mode", choices=["strict", "moderate", "permissive", "pentest"], 
                       default="moderate", help="安全模式")
    parser.add_argument("--dry-run", action="store_true", help="只生成命令，不执行")
    parser.add_argument("--simple", "-s", action="store_true", help="简单模式")
    parser.add_argument("--auto-sudo", action="store_true", help="自动为需要权限的命令添加sudo")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出模式")
    return parser.parse_args()

def init_config(args):
    """初始化配置"""
    config = Config()
    
    if args.model:
        config.MODEL = args.model
    
    if args.safe_mode == "strict":
        config.ALLOWED_COMMANDS = ["ls", "pwd", "echo", "cat", "head", "tail", "whoami", "date"]
    elif args.safe_mode == "permissive":
        config.ALLOWED_COMMANDS = []
    elif args.safe_mode == "pentest":
        config.PENTEST_MODE = True
    
    return config

def check_root_warning(color_class):
    """检查是否是root用户并显示警告"""
    import os
    if os.geteuid() == 0:
        safe_print(color_class.colorize("⚠️  警告: 正在以 root 用户身份运行", color_class.YELLOW), color_class)
        safe_print(color_class.colorize("   使用 root 权限需格外小心！", color_class.YELLOW), color_class)
        safe_print("-" * 40)

def print_colored_header(color_class):
    """打印彩色标题和欢迎信息"""
    try:
        # ASCII艺术标题
        safe_print("")
        kali_art = [
            "███████╗ ██████╗ ██╗  ██╗██╗   ██╗███████╗███╗   ██╗███████╗██╗  ██╗",
            "██╔════╝██╔═══██╗██║ ██╔╝██║   ██║██╔════╝████╗  ██║██╔════╝██║  ██║",
            "███████╗██║   ██║█████╔╝ ██║   ██║█████╗  ██╔██╗ ██║███████╗███████║",
            "╚════██║██║   ██║██╔═██╗ ██║   ██║██╔══╝  ██║╚██╗██║╚════██║██╔══██║",
            "███████║╚██████╔╝██║  ██╗╚██████╔╝███████╗██║ ╚████║███████║██║  ██║",
            "╚══════╝ ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝"
        ]
        
        # 打印渐变色的ASCII艺术
        colors = [color_class.MAGENTA, color_class.BLUE, color_class.CYAN, color_class.GREEN, color_class.YELLOW, color_class.RED]
        for i, line in enumerate(kali_art):
            color = colors[i % len(colors)]
            safe_print(color_class.colorize(line, color + color_class.BOLD), color_class)
        
        # 主标题
        safe_print("")
        main_title = "╔══════════════════════════════════════════════════════════════╗"
        title_text = "║                🚀 KaliSeek V1.0 渗透测试助手                ║"
        bottom_title = "╚══════════════════════════════════════════════════════════════╝"
        
        safe_print(color_class.colorize(main_title, color_class.MAGENTA + color_class.BOLD), color_class)
        safe_print(color_class.colorize(title_text, color_class.MAGENTA + color_class.BOLD), color_class)
        safe_print(color_class.colorize(bottom_title, color_class.MAGENTA + color_class.BOLD), color_class)
        safe_print("")
        
        # 欢迎信息
        welcome_box = [
            "╭────────────────────────────────────────────────────────────╮",
            "│                                                            │",
            "│   💫 欢迎使用智能渗透测试助手                              │",
            "│                                                            │",
            "│   🌟 功能特点:                                             │",
            "│   🔹 自然语言生成渗透测试命令                              │",
            "│   🔹 智能安全防护与风险提示                                │",
            "│   🔹 详细的命令解释与建议                                  │",
            "│   🔹 支持多种渗透测试工具                                  │",
            "│                                                            │",
            "│   👨‍💻 开发者: 邪灵                                        │",
            "│   📧 Email: lihuafeng1999@163.com                         │",
            "│                                                            │",
            "╰────────────────────────────────────────────────────────────╯"
        ]
        
        for i, line in enumerate(welcome_box):
            if "欢迎" in line:
                safe_print(color_class.colorize(line, color_class.CYAN + color_class.BOLD), color_class)
            elif "功能特点" in line or "🌟" in line:
                safe_print(color_class.colorize(line, color_class.YELLOW + color_class.BOLD), color_class)
            elif "🔹" in line:
                safe_print(color_class.colorize(line, color_class.GREEN), color_class)
            elif "开发者" in line or "Email" in line:
                safe_print(color_class.colorize(line, color_class.BLUE), color_class)
            else:
                safe_print(color_class.colorize(line, color_class.WHITE), color_class)
        
        safe_print("")
        
        # 使用说明
        usage_box = [
            "┌────────────────────────────────────────────────────────────┐",
            "│                     📖 快速开始指南                         │",
            "├────────────────────────────────────────────────────────────┤",
            "│   💡 输入您的需求，例如:                                   │",
            "│   • \"扫描192.168.1.1的开放端口\"                           │",
            "│   • \"检测当前网络中的主机\"                                │",
            "│   • \"分析Web应用安全漏洞\"                                 │",
            "│                                                            │",
            "│   ⚡ 常用命令:                                              │",
            "│   • help     - 显示详细帮助                                │",
            "│   • colors   - 显示颜色演示                                │",
            "│   • clear    - 清屏                                        │",
            "│   • quit     - 退出程序                                    │",
            "│                                                            │",
            "│   🛡️  安全提示:                                            │",
            "│   • 请在授权范围内使用本工具                               │",
            "│   • 高风险操作会要求确认                                   │",
            "│   • 使用 --safe-mode 调整安全等级                          │",
            "└────────────────────────────────────────────────────────────┘"
        ]
        
        for i, line in enumerate(usage_box):
            if "快速开始指南" in line:
                safe_print(color_class.colorize(line, color_class.MAGENTA + color_class.BOLD), color_class)
            elif "💡" in line or "输入您的需求" in line:
                safe_print(color_class.colorize(line, color_class.CYAN + color_class.BOLD), color_class)
            elif "•" in line:
                if "扫描" in line or "检测" in line or "分析" in line:
                    safe_print(color_class.colorize(line, color_class.GREEN), color_class)
                elif "help" in line or "colors" in line or "clear" in line or "quit" in line:
                    safe_print(color_class.colorize(line, color_class.YELLOW), color_class)
                elif "安全提示" in line:
                    safe_print(color_class.colorize(line, color_class.BLUE), color_class)
            elif "⚡" in line or "常用命令" in line:
                safe_print(color_class.colorize(line, color_class.YELLOW + color_class.BOLD), color_class)
            elif "🛡️" in line or "安全提示" in line:
                safe_print(color_class.colorize(line, color_class.RED + color_class.BOLD), color_class)
            else:
                safe_print(color_class.colorize(line, color_class.WHITE), color_class)
        
        safe_print("")
        
        # 底部提示
        bottom_line = "═" * 64
        safe_print(color_class.colorize(bottom_line, color_class.CYAN), color_class)
        prompt_text = "📝 请输入您的需求 (按 Ctrl+C 退出):"
        safe_print(color_class.colorize(prompt_text, color_class.MAGENTA + color_class.BOLD), color_class)
        safe_print(color_class.colorize(bottom_line, color_class.CYAN), color_class)
        safe_print("")
    except Exception:
        # 如果出现错误，使用简化的欢迎信息
        safe_print("\n" + "=" * 60)
        safe_print("KALISEEK V1.0 - 渗透测试助手")
        safe_print("=" * 60)
        safe_print("\n欢迎使用智能渗透测试助手")
        safe_print("输入 'help' 查看帮助，'quit' 退出")
        safe_print("-" * 40)

def main():
    args = setup_argparse()
    config = init_config(args)
    
    # 检查 API Key
    if not config.API_KEY:
        safe_print("错误: 未设置 DeepSeek API Key")
        safe_print("设置方法: export DEEPSEEK_API_KEY='your-key'")
        sys.exit(1)
    
    # 选择颜色类
    if args.no_color:
        color_class = NoColor
    else:
        color_class = Color
    
    # 检查root警告
    if not args.simple:
        check_root_warning(color_class)
    
    # 初始化组件
    safety_checker = SafetyChecker(config)
    llm_client = DeepSeekClient(config)
    cmd_handler = CommandHandler(safety_checker, llm_client)
    
    # 显示欢迎信息
    if not args.simple:
        if args.no_color:
            safe_print("\n欢迎使用KaliSeek V1.0")
            safe_print("\n这是一款可以使用自然语言进行渗透测试的工具")
            safe_print("\n开发者：邪灵，email：lihuafeng1999@163.com")
            safe_print("输入 'help' 查看帮助，'quit' 退出")
            safe_print("-" * 40)
        else:
            print_colored_header(color_class)
    
    while True:
        try:
            # 获取用户输入
            if args.simple:
                prompt = "> "
            else:
                prompt = color_class.colorize("\n🔍 >>> ", color_class.GREEN)
            
            user_input = input(prompt).strip()
            
            # 特殊命令处理
            if user_input.lower() in ['quit', 'exit', 'q']:
                if not args.simple:
                    safe_print(color_class.colorize("👋 再见!", color_class.CYAN), color_class)
                break
            elif user_input.lower() == 'help':
                print_help(args.no_color, color_class)
                continue
            elif user_input.lower() == 'clear':
                safe_print("\033c", end="")
                continue
            elif user_input.lower() == 'colors':
                print_color_demo(color_class)
                continue
            elif not user_input:
                continue
            
            # 生成命令
            if not args.simple:
                safe_print(color_class.colorize("🤔 正在分析需求...", color_class.BLUE), color_class)
            
            start_time = time.time()
            command = llm_client.generate_command(user_input)
            
            if not command:
                safe_print(color_class.colorize("❌ 无法生成命令", color_class.RED), color_class)
                continue
            
            # 自动添加sudo（如果启用）
            if args.auto_sudo:
                command = _auto_add_sudo(command, safety_checker, color_class)
            
            # 显示生成的命令
            if args.simple:
                safe_print(f"$ {command}")
            else:
                safe_print(color_class.colorize(f"📋 命令: ", color_class.YELLOW) + 
                          color_class.colorize(command, color_class.CYAN + color_class.BOLD), color_class)
            
            if args.dry_run:
                safe_print(color_class.colorize("（干跑模式，不执行）", color_class.MAGENTA), color_class)
                continue
            
            # 执行命令
            stdout, stderr, explanation = cmd_handler.execute_command(command)
            
            # 显示输出结果
            if stdout:
                if args.simple:
                    safe_print(stdout)
                else:
                    safe_print(color_class.colorize("\n📋 输出结果 ", color_class.GREEN) + 
                              color_class.colorize("─" * 40, color_class.GREEN), color_class)
                    safe_print(color_class.colorize(stdout, color_class.WHITE), color_class)
            
            if stderr:
                if args.simple:
                    safe_print(f"错误: {stderr[:100]}")
                else:
                    safe_print(color_class.colorize("\n❌ 错误信息 ", color_class.RED) + 
                              color_class.colorize("─" * 40, color_class.RED), color_class)
                    safe_print(color_class.colorize(stderr, color_class.YELLOW), color_class)
            
            # 显示AI解释（如果启用）
            if not args.no_explain and explanation:
                if args.simple or args.no_color:
                    safe_print(f"\n💡 解释: {explanation}")
                else:
                    # 根据内容判断解释类型
                    explanation_type = "normal"
                    if stderr:
                        explanation_type = "error"
                    elif "成功" in explanation or "完成" in explanation:
                        explanation_type = "success"
                    elif "建议" in explanation or "注意" in explanation:
                        explanation_type = "tip"
                    
                    color_class.print_explanation(explanation, explanation_type)
            
            # 显示执行时间
            if not args.simple and (stdout or stderr):
                elapsed_time = time.time() - start_time
                if elapsed_time < 1.0:
                    time_color = color_class.GREEN
                elif elapsed_time < 5.0:
                    time_color = color_class.YELLOW
                else:
                    time_color = color_class.RED
                safe_print(color_class.colorize(f"⏱️  用时: {elapsed_time:.2f}s", time_color), color_class)
                
        except KeyboardInterrupt:
            safe_print(color_class.colorize("\n🛑 程序退出", color_class.YELLOW), color_class)
            break
        except Exception as e:
            if not args.simple:
                safe_print(color_class.colorize(f"❌ 错误: {e}", color_class.RED), color_class)

def _auto_add_sudo(command: str, safety_checker, color_class) -> str:
    """自动为需要权限的命令添加sudo"""
    import re
    
    # 检查是否需要root权限
    privileged_patterns = [
        r"nmap.*-sS",      # SYN扫描
        r"nmap.*-O",       # OS检测
        r"nmap.*-sU",      # UDP扫描
        r"tcpdump",        # 抓包
        r"airmon-ng",      # 无线监控
        r"arpspoof",       # ARP欺骗
        r"ettercap",       # 中间人攻击
    ]
    
    for pattern in privileged_patterns:
        if re.search(pattern, command, re.IGNORECASE):
            # 检查命令是否已经有sudo
            if not command.startswith("sudo "):
                safe_print(color_class.colorize("💡 自动添加 sudo 前缀", color_class.MAGENTA), color_class)
                return "sudo " + command
    
    return command

def print_help(no_color=False, color_class=None):
    """打印帮助信息"""
    if no_color or color_class is None:
        help_text = """
智能命令行助手

常用命令:
  whoami    - 显示当前用户
  clear     - 清屏
  help      - 显示帮助
  quit      - 退出
  colors    - 显示颜色演示

参数:
  --no-color    禁用彩色输出
  --auto-sudo   自动为需要权限的命令添加sudo
  --no-explain  跳过输出解释
  --simple      简单模式
  --verbose     详细输出
        """
    else:
        help_text = f"""
{color_class.MAGENTA}智能命令行助手{color_class.RESET}

{color_class.YELLOW}常用命令:{color_class.RESET}
  {color_class.GREEN}whoami{color_class.RESET}    - 显示当前用户
  {color_class.GREEN}clear{color_class.RESET}     - 清屏
  {color_class.GREEN}help{color_class.RESET}      - 显示帮助
  {color_class.GREEN}quit{color_class.RESET}      - 退出
  {color_class.GREEN}colors{color_class.RESET}    - 显示颜色演示

{color_class.YELLOW}输出颜色说明:{color_class.RESET}
  {color_class.EXPLAIN_SUCCESS}绿色{color_class.RESET}  - 成功/正确信息
  {color_class.EXPLAIN_WARNING}红色{color_class.RESET}  - 错误/警告信息
  {color_class.EXPLAIN_TIP}黄色{color_class.RESET}    - 提示/建议
  {color_class.EXPLAIN_TITLE}洋红色{color_class.RESET} - 解释标题
  {color_class.EXPLAIN_BODY}青色{color_class.RESET}   - 解释正文

{color_class.YELLOW}参数:{color_class.RESET}
  {color_class.CYAN}--no-color{color_class.RESET}    禁用彩色输出
  {color_class.CYAN}--auto-sudo{color_class.RESET}   自动为需要权限的命令添加sudo
  {color_class.CYAN}--no-explain{color_class.RESET}  跳过输出解释
  {color_class.CYAN}--simple{color_class.RESET}      简单模式
  {color_class.CYAN}--verbose{color_class.RESET}     详细输出
        """
    safe_print(help_text)

def print_color_demo(color_class):
    """显示颜色演示"""
    demo_text = f"""
{color_class.colorize("🎨 颜色演示", color_class.MAGENTA + color_class.BOLD)}

{color_class.colorize("1. 基本颜色:", color_class.YELLOW)}
  {color_class.RED}红色文本{color_class.RESET}
  {color_class.GREEN}绿色文本{color_class.RESET}
  {color_class.YELLOW}黄色文本{color_class.RESET}
  {color_class.BLUE}蓝色文本{color_class.RESET}
  {color_class.MAGENTA}洋红色文本{color_class.RESET}
  {color_class.CYAN}青色文本{color_class.RESET}
  {color_class.WHITE}白色文本{color_class.RESET}

{color_class.colorize("2. 解释文本颜色:", color_class.YELLOW)}
  {color_class.EXPLAIN_TITLE}解释标题颜色{color_class.RESET}
  {color_class.EXPLAIN_BODY}解释正文颜色{color_class.RESET}
  {color_class.EXPLAIN_TIP}提示/建议颜色{color_class.RESET}
  {color_class.EXPLAIN_WARNING}警告颜色{color_class.RESET}
  {color_class.EXPLAIN_SUCCESS}成功颜色{color_class.RESET}

{color_class.colorize("3. 样式:", color_class.YELLOW)}
  {color_class.BOLD}粗体文本{color_class.RESET}
  {color_class.UNDERLINE}下划线文本{color_class.RESET}

{color_class.colorize("4. 示例解释:", color_class.YELLOW)}
"""
    
    safe_print(demo_text)
    
    # 模拟一个解释示例
    example_explanation = """命令执行成功分析

✅ 扫描完成: 发现3个开放端口
🔹 端口22: SSH服务 (安全远程访问)
🔹 端口80: HTTP服务 (网站访问)
🔹 端口443: HTTPS服务 (加密网站访问)

💡 安全建议:
• 确保SSH使用密钥认证
• 检查Web服务的安全配置
• 定期更新服务软件

注意: 所有服务均应配置适当的安全策略"""
    
    color_class.print_explanation(example_explanation, "success")
    
    safe_print(color_class.colorize("\n✅ 颜色演示完成", color_class.GREEN), color_class)

if __name__ == "__main__":
    main()
