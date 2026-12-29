# TodoTime

> 想到什么就一句话记下，到点它自己跳出来，不写完不让走。

Windows 本地待办与到期提醒工具。数据只存在你自己的电脑上（单个 SQLite 文件），程序没有任何网络请求，不需要注册、不需要登录、没有广告。

`Python 3.15` · `CustomTkinter` · `Windows 10/11 x64` · `v1.4.1` · `MIT`

![主界面](docs/preview-main.png)

---

## 为什么用它

手机上的待办应用都在催你联网、注册、开会员，提醒却常常被通知权限、免打扰、后台被杀掉吃掉。TodoTime 反过来：**常驻托盘、开机即查、没有网络就更能干活**。

| 优势 | 具体表现 |
| --- | --- |
| **零联网、零账号** | 没有任何网络代码，不需要注册登录，不存在数据上传；断网、内网、离线电脑上照常工作 |
| **开机就查，不靠推送** | 安装时勾选开机自启，启动即以 `--silent` 模式静默运行，托盘常驻；多久扫一次可设（默认 30 分钟） |
| **四种规则一句话设完** | 单次 / 每天 / 每周 / 工作日，一个按钮进面板选完就存，选的时候实时预告「到点提醒：明天 09:00」 |
| **周期任务勾完自动滚到下一次** | 勾选＝「这一次做完了」，自动推算下一次并显示倒计时；没做的会一直压在列表顶部 |
| **提醒强度跟着任务走** | 每条待办自己选「常规」还是「疯狂」：吃药、开会、交材料用疯狂，全屏铺满、40px 大字、必须处理才关得掉；日常琐事用常规浮窗，不打断手头的事 |
| **一眼看出轻重** | 整行浅红＝已超时，浅黄＝即将到期，白卡＝正常，灰字＝已完成；底色低饱和护眼灰绿，长时间盯不刺眼 |
| **数据是文件，不是账号** | 全部记录在一个 `todotime.db`（SQLite）里，随时可导出 / 导入 JSON 备份、可换机；**卸载不会删数据** |
| **交互稳** | 按钮、勾选框全部自绘，不依赖 CustomTkinter 的按钮事件——滚动区、弹窗里都点得动；后台检查异常写进 `error.log`，不静默失败 |

和常见方案对比：

| | 手机待办 App | 日历提醒 | TodoTime |
| --- | --- | --- | --- |
| 需要账号/联网 | 通常需要 | 需要 | **都不需要** |
| 提醒是否会被系统吃掉 | 免打扰/后台限制 | 依赖通知权限 | **本机弹窗，直接置顶** |
| 周期任务（每天/每周/工作日） | 需订阅或配置繁琐 | 支持但录入重 | **一个面板选完** |
| 数据归属 | 厂商服务器 | 厂商服务器 | **本机一个文件** |
| 安装体积/依赖 | 大 | 无 | **单 exe，托盘常驻** |

---

## 安装

1. 运行 `TodoTime-Setup-<version>.exe`
2. 在安装向导里勾选「开机后自动启动并检查待办」（默认已勾选）
3. 完成后桌面出现 TodoTime 图标，右下角托盘常驻一个小铃铛

卸载：开始菜单 → TodoTime → 卸载 TodoTime。**卸载不会删除你的待办数据。**

**下载**：安装包在 [GitHub Releases · v1.4.1](https://github.com/smallanorak/todotime/releases/download/v1.4.1/TodoTime-Setup-1.4.1.exe)（约 23 MB）。仓库只放源码，不存二进制；也可以按下面的「从源码构建」自行生成。

---

## 怎么用

**添加待办**：主窗口顶部输入一句话，回车即存。输入框右边先选这条待办的提醒方式（`常规 / 疯狂`，默认常规），再点时间按钮打开「提醒时间」面板，选单次还是周期、定具体时间。选好的安排会显示在按钮上：`单次 · 明天 09:00`、`每天 06:00`、`每周五 18:00`、`工作日 09:00`。

**标记完成**：点待办左侧方框。已完成的置灰并排到列表底部。

**提醒时间面板**：上面分段按钮选规则，下面填具体时间。单次用日期 + 时间，附 5 个快捷选项（今天 18:00 / 今晚 22:00 / 明天 09:00 / 后天 09:00 / 一周后）；周期只需选一个时刻，选「每周」会多一行选星期几。底部实时预告。

| 规则 | 说明 | 例子 |
| --- | --- | --- |
| 单次 | 某个具体日期时间到期，做完即结束（默认） | 12月20日 09:00 交材料 |
| 每天 | 每天同一时间 | 每天 06:00 喝够 8 杯水 |
| 每周 | 每周固定某天的固定时间 | 每周五 18:00 整理本周进度 |
| 工作日 | 周一到周五，周末自动跳过 | 工作日 06:00 提交当日日报 |

周期任务在列表里带一个绿色胶囊（如 `↻ 工作日 06:00`），后面跟本次到期时间与倒计时。

**提醒什么时候出现**

| 设置 | 作用 |
| --- | --- |
| 提前提醒 | 到期前多久开始提醒，默认提前 30 分钟；选「到点才提醒」则只在超时后提醒 |
| 后台检查间隔 | 自动检查的兜底间隔，默认 30 分钟；程序会优先按到期 / 提前 / 稍后时间点精确调度 |

程序启动后会立即检查一次待办；满足条件的待办弹提醒窗口，可逐条勾选完成、点「稍后提醒」30 分钟后再提（稍后状态会持久化，重启仍生效），或直接打开主界面。

**提醒方式分两层**：设置页只定义两种模式**长什么样**，具体用哪种由每条待办自己带。

| 模式 | 表现 |
| --- | --- |
| 常规 | 屏幕中上方弹出 540px 宽提醒窗，不挡其他窗口；新增待办时的默认选项 |
| 疯狂 | 铺满整块屏幕的大窗，40px 大字标题；勾完或点按钮才关闭，按 `Esc` 等于稍后提醒 |

- 新增待办时选「常规 / 疯狂」，编辑弹窗里随时能改；列表里疯狂任务带一个 `全屏` 小标记。
- 同一批到期待办按各自模式分流：常规的合成一个提醒窗，疯狂的单独一个全屏窗；已有提醒窗时新到期的并进去，不会叠出两个同类窗口。
- 疯狂背景可选 5 种深色（森林 / 墨黑 / 暗红 / 深棕 / 紫黑），也可点「图片…」挑自己的图片铺满屏幕（等比裁剪居中，内容浮在深色卡片上）。

**颜色含义**：整行浅红＝已超时，整行浅黄＝即将到期，白卡＝正常，灰字＝已完成。窗口底色低饱和护眼灰绿（`#C3DDC8`），卡片纯白，主按钮苔绿（`#4C7F55`）。

**关窗行为**：默认点右上角 × 直接退出（也可点窗口右上角「退出」）。想常驻托盘继续检查，去设置打开「关闭窗口后留在托盘」；之后点 × 只是收到托盘，彻底退出用托盘右键 → 退出。

**出问题时**：界面异常写入 `%APPDATA%\TodoTime\error.log`，反馈时带上这个文件。

---

## 截图

| 提醒时间面板 | 周期设置 |
| --- | --- |
| ![](docs/preview-schedule.png) | ![](docs/preview-schedule-weekly.png) |

| 提醒窗口 | 多条待办一起提醒 |
| --- | --- |
| ![](docs/preview-reminder.png) | ![](docs/preview-reminder-multi.png) |

| 疯狂模式 | 编辑弹窗（含提醒方式） |
| --- | --- |
| ![](docs/preview-crazy.png) | ![](docs/preview-editor.png) |

| 设置 |
| --- |
| ![](docs/preview-settings.png) |

截图由 `build/shots.py` 生成：临时数据目录 + 示例待办，不碰真实数据，也不写开机启动项。

---

## 数据与隐私

- 待办：`%APPDATA%\TodoTime\todotime.db`（SQLite 单文件）
- 备份：设置页「导出备份」/「导入备份」JSON；导入前和清空全部待办前都会自动在数据目录留存当前数据备份；卸载不删数据
- 日志：`%APPDATA%\TodoTime\error.log`
- 程序不发起任何网络请求，不含统计、崩溃上报、自动更新

---

## 从源码构建

```powershell
# 环境
python -m venv .venv315
.venv315\Scripts\python.exe -m pip install -r requirements.txt

# 运行
.venv315\Scripts\python.exe src\main.py

# 打包 exe
.venv315\Scripts\python.exe -m PyInstaller --noconfirm --onefile --windowed --name TodoTime `
  --icon src\assets\icon.ico --add-data "src\assets;assets" --collect-all customtkinter `
  --hidden-import pystray._win32 --paths src src\main.py

# 生成安装包（需 Inno Setup 6）
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" build\installer.iss
```

目录结构：

```
src/
  main.py              入口（单实例、异常日志）
  assets/              icon.ico、tray.png
  core/                路径、SQLite 存储、状态判定、周期计算、开机自启、单实例、异常日志
  ui/                  主题、主窗口、卡片、提醒弹窗、疯狂提醒、编辑弹窗、设置、托盘、自绘控件
build/
  installer.iss        Inno Setup 安装脚本
  ChineseSimplified.isl 安装向导中文语言文件
  make_icons.py        由 icon_src.png 生成 ico / 托盘图标
  shots.py             重新生成 docs/ 预览图（临时数据目录，不碰真实待办）
  smoke_test.py        功能自检（逻辑层，31 项）
  verify_ui.py         界面交互回归（14 项：按钮、时间面板、周期添加、提醒方式）
docs/                  界面预览图
```

回归脚本：

```powershell
.venv315\Scripts\python.exe build\smoke_test.py
.venv315\Scripts\python.exe build\verify_ui.py
.venv315\Scripts\python.exe build\shots.py      # 重新生成 docs/ 预览图
```

改版本号要同时改两处：`src/core/version.py` 与 `build/installer.iss` 的 `MyAppVersion`。

---

## 常见问题

**开机没弹提醒？** 先在设置里确认「开机后自动检查待办」是开的；再看注册表 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` 里是否有 TodoTime 项。Windows 的「启动应用」开关关掉也会导致不启动。

**提醒弹窗不出现？** 检查该待办是否已被勾选完成，以及是否在「稍后提醒」的 30 分钟冷却期内。

**以前设置里的「提醒方式」去哪了？** 1.4.0 起提醒方式跟着每条待办走：新增或编辑待办时选「常规 / 疯狂」，默认常规；设置页只保留两种模式的样子（疯狂背景也在这里选）。

**点了按钮没反应？** 1.2.0 起按钮已换成自绘控件修复这类问题。若仍遇到，把 `%APPDATA%\TodoTime\error.log` 发出来看堆栈。

**数据会被上传吗？** 不会。程序没有任何网络请求。

---

## 联系与咨询

- 联系邮箱：[cxb_work@aliyun.com](mailto:cxb_work@aliyun.com)
- 可承接：软件定制、运维托管、生产问题排查
- 了解更多：[smallanorak.github.io](https://smallanorak.github.io/)

## 许可

[MIT](LICENSE)

---

**English**: TodoTime is a local-first Windows todo and deadline reminder. One-line capture, four schedule rules (once / daily / weekly / workdays), background checks from the tray, and a per-task choice between a normal popup and a full-screen "insane" reminder that won't go away until you handle it. All data lives in a single SQLite file, and the app makes no network requests.

