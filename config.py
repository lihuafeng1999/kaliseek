#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
config.py - Configuration module
"""

import os
import re
from typing import Dict

class Config:
    """Configuration manager class"""
    
    def __init__(self):
        # DeepSeek API Configuration
        self.API_KEY = os.getenv("DEEPSEEK_API_KEY", "sk-eac4ed5191e84068989a3276eb0d99ce")
        self.API_URL = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
        self.MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        
        # Allowed commands whitelist
        self.ALLOWED_COMMANDS = [
            # ... (保持原有的命令列表不变)
        ]
        
        # Remove duplicates
        self.ALLOWED_COMMANDS = list(dict.fromkeys(self.ALLOWED_COMMANDS))
        
        # Blocked keywords
        self.BLOCKED_KEYWORDS = [
            # ... (保持原有的黑名单不变)
        ]
        
        # Tool-specific restrictions
        self.TOOL_SPECIFIC_RESTRICTIONS = {
            # ... (保持原有的工具限制不变)
        }
        
        # Program configuration - 移除CONFIRM_BEFORE_EXECUTE
        self.LOG_FILE = "nl2cmd.log"
        self.MAX_OUTPUT_LENGTH = 5000
        
        # Pentest mode configuration
        self.PENTEST_MODE = False
        self.TARGET_NETWORKS = ["192.168.0.0/24", "10.0.0.0/24"]
        self.FORBIDDEN_TARGETS = ["8.8.8.8", "1.1.1.1", "google.com"]
    
    def validate_config(self) -> bool:
        # ... (保持原有验证逻辑不变)
        pass
    
    def get_tool_count(self) -> Dict:
        # ... (保持原有统计逻辑不变)
        pass
    
    def __str__(self) -> str:
        # ... (保持原有字符串表示逻辑不变)
        pass


# Create global configuration instance
config = Config()


if __name__ == "__main__":
    # Test the configuration
    print(config)
    
    # Validate configuration
    if config.validate_config():
        print("\n✅ Configuration validation passed")
    else:
        print("\n❌ Configuration validation failed")
