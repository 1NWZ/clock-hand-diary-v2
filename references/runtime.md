# 构建与渲染

依赖：Python 3 + Pillow；Node.js + @napi-rs/canvas；FFmpeg。优先使用环境已有运行时。在Codex桌面可用load_workspace_dependencies定位。缺少依赖时按环境权限安装，勿绕过权限或把机器特定路径写入Skill逻辑。

路径均相对scene.json所在目录。示例（把照片与AI背景替换为实际素材）：
```json
{
  "width": 1080, "height": 1440, "fps": 30,
  "title": "", "subtitle": "",
  "background": "assets/paper.png",
  "palette": {"background": "#7e897a", "accent": "#bda774"},
  "photos": [
    {"path": "assets/photo-01.jpg", "focus": [0.5, 0.42], "fit": "cover", "tilt": -2},
    {"path": "assets/photo-02.jpg", "fit": "contain", "aspect": 0.75}
  ]
}
```

`aspect`是显示高度/宽度，不是宽高比；`width`为单张照片宽度占画布宽度，默认1–3张0.25，4–9张0.19。`focus`为0–1范围裁切锚点，`fit=contain`完整显示照片；透明图在此渲染器作为矩形照片处理，不用于主体抠图。`tilt`单位度，建议±3。长横图优先contain或aspect<1。传入标题需检查长度和字体，Canvas字号默认按画布缩放。

时序默认：lead=.35s，sweep=max(5.4,n×.7)s，hold=1.2s，fade=.5s，reveal=.22s，startAngle=15°（从正上方向顺时针计）。总时长由这四段相加。第i张的角度为startAngle+360i/n，出现时刻为lead+i×sweep/n，i从0开始。

```bash
python3 /path/to/clock-hand-diary/scripts/build.py scene.json --out result
node /path/to/clock-hand-diary/scripts/export.mjs result/diary.html result /path/to/ffmpeg
```

`CANVAS_PATH`可指向@napi-rs/canvas包绝对路径，不指定时使用标准Node包解析。FFmpeg位置作为第三个参数传入。导出器在原生Canvas中执行与网页相同的绘制代码，通过stdin喂PNG，不在磁盘保存所有帧；check-*.png为抽帧检查图。浏览器播放功能须另行验证，原生导出成功不等于已验证浏览器交互。

先以540×720检查布局，确认后1080×1440导出。scene.resolved.json是含嵌入图像的已解析配置，用于追溯，不能直接替代原scene.json重新构建。网页不访问网络，含播放、暂停和进度条；可调用window.ready、window.pause()、window.renderFrame(t)进行确定性截帧。

验收应覆盖1张、普通数量和9张。首帧为空纸底，末帧接近空纸底；最终完整布局看cover.png。用FFmpeg实际解码diary.mp4而不仅查看render-report.json。若缺少编码器，保留HTML预览并如实说明未导出MP4，不将静态封面称为成片。音乐不在当前导出器内，需用户要求后单独混音。

## 优先入口：先代码，后视频

只生成动态代码（无需Node、Canvas包、FFmpeg或AI图片）：
```bash
python3 /path/to/clock-hand-diary/scripts/run.py scene.json --out result
```
同时导出视频：
```bash
python3 /path/to/clock-hand-diary/scripts/run.py scene.json --out result --video --node /path/to/node --ffmpeg /path/to/ffmpeg
```
只需要Python与Pillow即可生成代码。`diary.html`内嵌全部JS及图片，可直接打开；`index.html`引用同目录的`animation.js`，用于修改动画。两种入口使用相同源代码。修改独立JS只影响index.html；重新构建将覆盖生成文件。

导出脚本依次尝试CANVAS_PATH、标准Node包解析、所选Node运行时相邻的node_modules。若仍缺包，通过`--canvas /path/to/@napi-rs/canvas`指定。run.py依次尝试`--ffmpeg`、FFMPEG_PATH、PATH与Python的imageio_ffmpeg。`build-status.json`分别记录code和video状态；视频失败返回2，保留已生成的代码文件。不要把这类失败表述为“无法产出动态代码”。
