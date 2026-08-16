import os
import json
import re


def setup_as_function():
    # 1. 寻找当前体系根目录下的配置文件
    config_path = "setting_file.json"
    if not os.path.exists(config_path):
        print("❌ 错误：当前目录下未发现 setting_file.json。")
        print("💡 请先运行 soft_find 生成环境配置。")
        return

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            settings = json.load(f)
        scripts_path = settings["auto_paths"]["scripts"]  #
    except Exception as e:
        print(f"❌ 读取配置失败: {e}")
        return

    # 2. 定义 Zsh 函数块
    # 使用动态读取 json 的方式，保证换电脑后只要重跑 soft_find 即可生效
    zsh_code = f"""
# >>> MINAI AUTOMATION MODULE [START] >>>
as() {{
    if [[ ! -f "setting_file.json" ]]; then
        echo "❌ 错误: 当前目录缺少 setting_file.json"
        return 1
    fi
    local S_DIR=$(python3 -c "import json; print(json.load(open('setting_file.json'))['auto_paths']['scripts'])")
    if [[ -f "$S_DIR/$1.py" ]]; then
        python3 "$S_DIR/$1.py" "${{@:2}}"
    else
        echo "❌ 找不到脚本: $1.py"
    fi
}}
alias as/em_mdp_file="as em_mdp_file"
alias as/nvt_mdp_file="as nvt_mdp_file"
alias as/npt_mdp_file="as npt_mdp_file"
alias as/md_mdp_file="as md_mdp_file"
alias as/em="as em"
alias as/nvt="as nvt"
alias as/npt="as npt"
alias as/md="as md"
# <<< MINAI AUTOMATION MODULE [END] <<<
"""

    zshrc_path = os.path.expanduser("~/.zshrc")

    # 3. 写入或更新 .zshrc
    if os.path.exists(zshrc_path):
        with open(zshrc_path, "r") as f:
            content = f.read()

        # 如果已存在则更新，不存在则追加
        pattern = r"# >>> MINAI AUTOMATION MODULE \[START\].*?# <<< MINAI AUTOMATION MODULE \[END\] <<<"
        if re.search(pattern, content, re.DOTALL):
            content = re.sub(pattern, zsh_code, content, flags=re.DOTALL)
            print("🔄 已更新 ~/.zshrc 中的自动化函数。")
        else:
            content += zsh_code
            print("📝 已向 ~/.zshrc 注入自动化函数。")

        with open(zshrc_path, "w") as f:
            f.write(content)

        print(f"✅ 配置完成！请执行: source ~/.zshrc")
    else:
        print("❌ 未找到 ~/.zshrc，请确认当前环境使用 Zsh。")


if __name__ == "__main__":
    setup_as_function()