#!/bin/bash

# 进入项目目录
cd "$(dirname "$0")"

# 激活虚拟环境
source venv/bin/activate

# 运行你的 Agent
python3 doc_main.py

# 结束后退出虚拟环境
deactivate