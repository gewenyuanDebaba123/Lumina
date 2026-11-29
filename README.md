# Lumina

> 将桌面端 **Anki** 改造为极简沉浸式背单词体验（macOS 深度打磨版）——融合 **FSRS 新一代遗忘曲线**、不背单词风格全屏实景界面、**< 3ms** Web Audio 内存秒播发音、微软 Copilot V2 对话级高清例句语音、柯林斯全屏下拉查词与免费 Apple Vision 识图导入。

<p align="center">
  <img src="assets/Lumina.png" alt="Lumina App Icon" width="128" />
</p>

---

## 核心特性

- **极简实景首页**：内置 **100 张**精选实景风景图库（支持 2×3 随机刷新与毛玻璃过渡动画、10 秒防抖冷却）、每日一词、签到打卡与实时未完成词数 Dock 红点角标。
- **严谨记忆流与进度持久化**：
  - **新词学习（Learn）**：3 关递进（四选一辨义 → 例句语境 + 提示一下 → 无提示终极回想），四选一支持原地变色停顿与**双击定格**（底部「看答案」自动切换为「继续」）。
  - **智能复习（Review）**：自动启用 **FSRS** 算法 + 当日 3 小时巩固复习节点，含「认识 / 模糊 / 忘记了」与「看中文想英文」回炉机制，支持详情页「记错了」原地撤销。
  - **断点续背 & 轮后巩固**：中途随时退出自动保存本轮队列进度，再次进入绝不重复已过单词；每轮结束提供极简拼写测试与本轮「小结」词表。
- **超低延迟真人 + 高清神经发音**：
  - 单词采用有道真人录音室发音（英音 / 美音），前端 Web Audio API 预解码 + 自动裁切前导静音，点击响应 **`< 3ms`**；点击单词可一键切换音节圆点拆分（`hu·mid`）并发音。
  - 例句采用微软 **Copilot V2 对话级自然人声**（自然语速无变速失真），进入详情页支持自动衔接朗读例句（可在设置开关）。
- **主页下拉极简查词（柯林斯独立详情页）**：在主页空白处按住鼠标左键下拉（带速度上限平滑虚化跟随），或按 `⌘K` 唤出；支持中英双语检索，点击任意词条进入不背单词同款**柯林斯 / 例句 / 搭配 / 派生 / 近义**全屏详情页并支持一键加入当前词书。
- **免费智能识图导入**：支持拍照/截图、PDF、Word、CSV、TXT 或直接粘贴文本，默认调用 macOS 原生 Apple Vision OCR 免费识别并自动补全音标、例句、搭配与近义词，一键生成新词书。
- **朴素扁平原生设置面板**：底部三入口固定直达（左：个人中心 / 中：词书与导入 / 右：壁纸与偏好），支持 **3 档全局页面字体大小**（`紧凑 / 标准 / 偏大`）一键实时生效与丝滑滑动分段控件。

---

## 给同学用：复制这段提示词发给你的 AI Agent 一键安装

把下面这段话完整复制，发给任意具备终端能力的 AI Agent（Antigravity / Claude Code / Cursor / Codex 等），即可全自动完成安装与配置：

```text
请帮我在我的 Mac 上一键安装 Lumina（基于 Anki 桌面端的极简沉浸式背单词插件）：
仓库地址：https://github.com/gewenyuanDebaba123/Lumina

请按以下步骤执行：
1. 检查是否已安装 Anki 桌面端（/Applications/Anki.app 或 /Applications/Lumina.app）；如果未安装，优先通过 Homebrew（brew install --cask anki）安装，若没有 Homebrew 则引导我从 https://apps.ankiweb.net 下载安装 macOS 版 Anki 并首次打开初始化一次。
2. 浅克隆该仓库到临时目录：
   git clone --depth 1 https://github.com/gewenyuanDebaba123/Lumina.git /tmp/lumina-install
3. 运行安装脚本（安装插件 + 隔离环境的 edge-tts 高清例句语音引擎 + 替换应用图标）：
   cd /tmp/lumina-install && chmod +x install.sh && ./install.sh --icon
   （如果我希望顺便把应用改名为 Lumina.app，把 --icon 换成 --rename-app）
4. 清理临时目录 rm -rf /tmp/lumina-install，确认插件目录 ~/Library/Application Support/Anki2/addons21/bubei_theme 完整无误，然后告诉我按 Cmd+Q 重启应用即可开始使用。
```

> **提示**：首次启动后，点击主页底部**中间按钮 → 智能导入**，即可直接拖入你的单词表照片 / PDF / Word / TXT，免费自动补全音标例句并一键建词书。

---

## 手动命令行一键安装（macOS）

前提：已安装 [Anki Desktop](https://apps.ankiweb.net/)（23.10+ / 24.x / 25.x，支持 Apple Silicon 与 Intel Mac）。

```bash
git clone --depth 1 https://github.com/gewenyuanDebaba123/Lumina.git /tmp/lumina-install \
  && cd /tmp/lumina-install \
  && chmod +x install.sh \
  && ./install.sh --icon \
  && rm -rf /tmp/lumina-install
```

如需同时将 `/Applications/Anki.app` 重命名为 `/Applications/Lumina.app`（不破坏 macOS 公证签名），把 `--icon` 改为 `--rename-app` 即可。

---

## 常用快捷键

| 场景 | 快捷键 | 功能 |
| :--- | :--- | :--- |
| **主页** | `L` / `R` | 开始 Learn / Review |
| **主页** | 鼠标左键下拉 或 `⌘K` | 唤出下拉查词（柯林斯词典） |
| **四选一** | `1` `2` `3` `4` | 选择释义（双击卡片或连按可定格当前页） |
| **四选一** | `Space` / `Enter` | 看答案 / 定格后进入详情页 |
| **回想 / 复习** | `Q` / `W` / `E` | 认识 / 模糊 / 忘记了（不认识） |
| **详情页** | `Space` / `E` | 下一词 / 记错了 |
| **详情页** | `V` / `S` / `J` `K` / `N` | 读单词 / 读例句 / 切换标签 / 编辑笔记 |
| **全局学习** | `C` / `F` / `Del` / `Esc` | 收藏 / 拼写测试 / 标熟 / 保存进度并返回首页 |

---

## 隐私与安全说明

- `.gitignore` 已默认排除所有个人学习状态（`user_state.json`）、本地查词缓存（`dict_cache.json`）、本地音频缓存（`audio_cache/`）与虚拟环境（`.venv/`）。
- 更换应用图标使用 macOS 原生 `NSWorkspace.setIcon` 扩展属性机制，不篡改 Anki 签名包内容，完全通过 Gatekeeper 校验。

## License

[MIT](./LICENSE)
