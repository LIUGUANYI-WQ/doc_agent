import os
import json
import requests
import sys
from dotenv import load_dotenv

# ===================== 关键修复：强制设置UTF-8编码 =====================
# 强制Python标准输出/输入使用UTF-8
sys.stdout.reconfigure(encoding='utf-8')
sys.stdin.reconfigure(encoding='utf-8')

# 也可以设置环境变量（可选，双保险）
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["LC_ALL"] = "C.UTF-8"
os.environ["LANG"] = "C.UTF-8"
# =====================================================================

# ===================== 加载环境变量 =====================
load_dotenv()  # 加载.env文件
API_KEY = os.getenv("API_KEY")  
MODEL = os.getenv("MODEL") 
# ============================================================

# --------------------- 工具函数：你要的核心功能 ---------------------
def list_files():
    """列出当前目录所有文件"""
    try:
        files = [f for f in os.listdir(".") if os.path.isfile(f)]
        return f"当前目录文件：{files}"
    except Exception as e:
        return f"列出文件失败：{str(e)}"

def rename_file(old_name, new_name):
    """重命名文件"""
    if not os.path.exists(old_name):
        return f"错误：未找到文件 {old_name}"
    if os.path.exists(new_name):
        return f"错误：文件 {new_name} 已存在"
    try:
        os.rename(old_name, new_name)
        return f"成功：{old_name} → {new_name}"
    except Exception as e:
        return f"重命名失败：{str(e)}"

def get_file_info(filename):
    """查看文件信息"""
    if not os.path.exists(filename):
        return f"错误：未找到文件 {filename}"
    try:
        stat = os.stat(filename)
        from datetime import datetime
        return f"""文件信息：
名称：{filename}
大小：{stat.st_size} 字节
创建时间：{datetime.fromtimestamp(stat.st_ctime)}
修改时间：{datetime.fromtimestamp(stat.st_mtime)}"""
    except Exception as e:
        return f"获取信息失败：{str(e)}"

def read_file(filename):
    """读取文件内容"""
    if not os.path.exists(filename):
        return f"错误：未找到文件 {filename}"
    if not os.path.isfile(filename):
        return f"错误：{filename} 不是文件"
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            content = f.read()
        if len(content) > 2000:
            return f"文件内容（前2000字符）：\n{content[:2000]}\n...（内容过长，已截断）"
        return f"文件内容：\n{content}"
    except Exception as e:
        return f"读取文件失败：{str(e)}"

def write_file(filename, content):
    """创建或覆盖文件内容"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"成功：已创建/更新文件 {filename}"
    except Exception as e:
        return f"写入文件失败：{str(e)}"

def delete_file(filename):
    """删除文件"""
    if not os.path.exists(filename):
        return f"错误：未找到文件 {filename}"
    if not os.path.isfile(filename):
        return f"错误：{filename} 不是文件"
    try:
        os.remove(filename)
        return f"成功：已删除文件 {filename}"
    except Exception as e:
        return f"删除文件失败：{str(e)}"

# --------------------- 调用 ---------------------
def call_qwen(prompt):
    url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json; charset=utf-8"  # 强制指定UTF-8
    }
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1
    }
    try:
        # 关键：用json参数自动处理UTF-8编码，避免手动转义
        res = requests.post(url, headers=headers, json=data, timeout=60)
        res.raise_for_status()  # 捕获HTTP错误（如401/403）
        return res.json()["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as e:
        return f"API请求错误：HTTP {res.status_code} - {res.text}"
    except Exception as e:
        return f"模型调用失败：{str(e)}"

# --------------------- Agent 主逻辑（修复工具解析） ---------------------
def agent_run(user_input):
    system_prompt = f"""
你是一个文件管理助手，只能使用以下6个工具：

1. list_files() → 列出当前目录所有文件和目录
2. rename_file(old_name, new_name) → 重命名文件或目录
3. get_file_info(filename) → 查看文件详细信息
4. read_file(filename) → 读取文件内容
5. write_file(filename, content) → 创建或覆盖文件内容
6. delete_file(filename) → 删除文件

规则：
- 如果用户要查看目录列表 → 用 list_files，不需要参数
- 如果用户要查看文件内容 → 用 read_file，参数是 filename
- 如果用户要查看文件信息（大小、时间等）→ 用 get_file_info，参数是 filename
- 如果要改名 → 用 rename_file，参数是 old_name 和 new_name
- 如果要创建或修改文件内容 → 用 write_file，参数是 filename 和 content
- 如果要删除文件 → 用 delete_file，参数是 filename
- 如果文件不存在，必须返回错误
- 输出必须严格按照JSON格式，例如：
{{"tool": "list_files"}} 
{{"tool": "rename_file", "args": {{"old_name": "a.txt", "new_name": "b.txt"}}}}
{{"tool": "get_file_info", "args": {{"filename": "test.txt"}}}}
{{"tool": "read_file", "args": {{"filename": "test.txt"}}}}
{{"tool": "write_file", "args": {{"filename": "new.txt", "content": "Hello World"}}}}
{{"tool": "delete_file", "args": {{"filename": "old.txt"}}}}

用户输入：{user_input}
"""

    # 让千问决定用什么工具
    response = call_qwen(system_prompt)
    
    # 解析JSON（比之前的字符串匹配更稳定）
    try:
        decision = json.loads(response)
        tool = decision.get("tool")
        args = decision.get("args", {})
    except json.JSONDecodeError:
        return f"模型返回格式错误：{response}"

    # 执行工具
    if tool == "list_files":
        return list_files()
    elif tool == "rename_file":
        old = args.get("old_name")
        new = args.get("new_name")
        if not old or not new:
            return "错误：缺少重命名参数"
        return rename_file(old, new)
    elif tool == "get_file_info":
        fname = args.get("filename")
        if not fname:
            return "错误：缺少文件名参数"
        return get_file_info(fname)
    elif tool == "read_file":
        fname = args.get("filename")
        if not fname:
            return "错误：缺少文件名参数"
        return read_file(fname)
    elif tool == "write_file":
        fname = args.get("filename")
        content = args.get("content", "")
        if not fname:
            return "错误：缺少文件名参数"
        return write_file(fname, content)
    elif tool == "delete_file":
        fname = args.get("filename")
        if not fname:
            return "错误：缺少文件名参数"
        return delete_file(fname)
    else:
        return response

# --------------------- 运行 ---------------------
if __name__ == "__main__":
    print("🔥 本地文件管理 Agent 已启动")
    print("支持：查看目录、重命名文件、查看文件信息、读取文件、创建/修改文件、删除文件\n")
    
    while True:
        try:
            i = input("你：").strip()
        except UnicodeDecodeError:
            # 处理编码问题
            i = sys.stdin.readline().strip()
        if i in ["退出", "exit", "quit"]:
            break
        print("Agent：", agent_run(i), "\n")