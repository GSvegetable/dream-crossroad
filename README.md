# 1888 · 白教堂区酒馆

> Jack the Ripper 案发年代的东伦敦工人阶层酒馆（public bar）内景 · Godot 4.8 · 2026-12-25

## 在线预览

**https://gsvegetable.github.io/dream-crossroad/**

手机浏览器直接打开即可（带 PWA，可添加到主屏幕）。

想看和 Cycles 参考渲染逐像素对齐的那个机位，网址后面加参数：
`https://gsvegetable.github.io/dream-crossroad/?cshot=hero`（或 `?cshot=bar`）。

**现在可以在屋子里走动了。** 进门默认是自动巡览：镜头自己走一条线路 —— 门口第一眼 → 吧台 → 壁炉 → 窗 → 绕一圈回来，每到一处停下来慢慢转头看，起身、停下、转头都是人走路的样子。

随时可以接管：

| 操作 | 手机 | 电脑 |
|---|---|---|
| 走 | 左半屏按住拖动（摇杆出现在手指按下的地方） | W A S D / 方向键 |
| 转头 | 右半屏拖动 | 按住鼠标拖动 |
| 巡览 / 自由 | 右上角按钮切换 | 右上角按钮切换 |
| 重新走一遍 | 右下角「从头走」 | 右下角「从头走」 |

## 安卓 APP（APK）

同一套场景打成安卓安装包，跑 **Mobile 渲染器**（Godot 4.8 的 Vulkan 移动端前向管线）；网页版仍旧是 Compatibility（WebGL2）。

| | 网页版 | 安卓 APP |
|---|---|---|
| 渲染器 | Compatibility（WebGL2） | Mobile（Vulkan） |
| 色彩管线 | 每材质色调映射 | 线性 HDR → 后期 → AgX + 辉光 |
| 抗锯齿 | 无 | 2x MSAA（运行时开，低端机可改 4x 或关） |
| 帧率 | 受浏览器限制 | 原生，跟手 |

- 包名 `com.gsvegetable.dreamcrossroad`，应用名「1888 Tavern」
- 架构 arm64-v8a，minSdk 24（安卓 7.0 及以上），targetSdk 36
- 包体 46.8 MB（场景 glb + 烘焙光照贴图 + 扫描 PBR 贴图全在包里）
- 签名用一次性本地调试密钥，私钥不入库

安装：APK 传到手机 → 用 MT管理器或文件管理器点开 → 系统提示「允许安装未知来源应用」→ 允许 → 装完。

重新出包（需要 JDK 17 + Android SDK，密钥不入库）：

    keytool -genkeypair -v -keystore debug.keystore -alias androiddebugkey \
        -keyalg RSA -keysize 2048 -validity 10000 -storepass android -keypass android
    # 把 keystore/release、keystore/release_user、keystore/release_password 三行填进
    # project/export_presets.cfg 的 [preset.1.options]
    godot --headless --import && godot --headless --export-release "Android" dream-crossroad.apk

**后期滤镜在两个渲染器里是两套标定**（`project/post.gdshader` 的 `hdr_mode`）：Compatibility 的 screen texture 是色调映射后的显示值，Forward+/Mobile 是线性 HDR，同一组参数在两个空间里差近十倍 —— 直接照搬网页版的暗部抬升，房间会发灰发闷。网页版那条分支逐位没动，线上版本不受影响。

## 画面

![全景](preview/pub_room.png)

![吧台](preview/pub_bar.png)

![壁炉](preview/pub_fire.png)

![窗](preview/pub_window.png)

## 这间屋子是什么

一间 1888 年白教堂区（Whitechapel / Spitalfields）的**工人阶层 public house**。不是华丽酒廊，是穷工人喝酒的地方：地上撒锯末、长凳、痰盂、煤气灯。

场景里的每一个陈设都对着史料做的，不是凭感觉摆的。完整考据见 **[HISTORY.md](HISTORY.md)**。

| 考据 | 场景里的体现 |
|---|---|
| public bar 地上撒锯末 | 锯末铺在吧台前的公共区，边缘用着色器淡出化进木板地 |
| 一间酒馆是"四间" | 中央一个吧台服务所有隔间；工作人员走动，客人不动 |
| 私座用磨砂玻璃和传菜口 | 吧台右侧一段磨砂玻璃隔断，齐眼高处是可转动的玻璃小窗（snob screen） |
| 吧台背景墙是门面 | 桃花心木框 + 三层搁板 + 一排瓶子 + 暗玻璃背板 |
| 柜台有脚踏铜栏 | 黄铜踏杆 + 深色石台面 |
| 煤气灯照明 | 顶部五盏黄铜吊灯，暖色，带辉光 |
| 壁炉生火 | 砖砌烟囱 + 熏黑的炉膛 + 煤块 + 着色器火焰 + 飞散的火星 |
| 窗是酸蚀镶金的 | 透光但从外面看不见里面；窗外是煤气路灯与对面的墙 |
| 空气里是煤气味烟味 | 指数雾 + 空气中的尘埃颗粒 + 窗光在烟里拉出的光柱 |

## 走动视角

![走动](preview/walk_room.png)

第一人是站在东南角往吧台看的样子。走到哪一步、停在哪一站，镜头都会自己转到该看的东西上。

## 走动模式是怎么做的

`project/walker.gd`（第一人称控制器 + 巡览路线）与 `project/hud.gd`（虚拟摇杆 + 按钮）。

- **走路像人**：起步有加速度（6 m/s²），停下有减速（9 m/s²），走快了身体有轻微的上下起伏和左右摆，步频跟着走过的距离走；停下之后那点起伏会慢慢收掉，只剩一点几乎看不见的呼吸。
- **巡览路线**是 11 个站点的闭环（`TOUR` 常量），每站写清楚站位、看哪里、停多久、停的时候从哪看到哪。到站前自动收速，到站时刚好停住；停留期间视线用缓动曲线慢慢从第一个看点移到第二个看点，不是硬切。
- **不穿墙**：房间壳、吧台、壁炉、隔断、桌椅酒桶都是按 `blender/bl_scene.py` 的布局常量摆的碰撞盒（每个盒子单独命名，调试时一眼看出撞到了谁）。
- 相机焦距从固定机位的 62° 收到 54°（≈35mm 镜头），第一人称下畸变更自然，也和 Cycles 参考渲染用同一支镜头。

## 画质是怎么来的

第一版是在 Godot 里用方块拼出来的、没有全局光照的屋子 —— 家具没有影子，墙角没有暗部，整间屋子一层均匀的橙色。那不是"差一点"，是方法不对。

现在这一版的做法换了：

1. **Blender 建模**（`project/blender/bl_scene.py`）。所有几何用代码生成，但该有的工艺都有：倒角、线脚（踢脚、挂镜线、檐口）、车削出来的酒瓶和灯座、旋转成型的酒桶。倒角不是为了好看 —— 没有倒角就没有高光，边缘就是一条死线。
2. **Cycles 路径追踪烘焙光照贴图**（`bake_lightmap.py`）。五盏煤气灯、炉火、窗外街灯的光在 Blender 里算好，烘进两张贴图（主图集 2048²，道具图集 1024²）。间接光、软阴影、墙角和桌下的暗部、炉火在地板上的橙色反光，全都是路径追踪的结果。
3. **Godot 只负责加载**。着色器把光照贴图乘上反照率输出，实时灯只贡献高光。运行时就是一次贴图采样，手机也跑得动。
4. **炉火闪烁**：炉火单独烘一遍存成灰度图，着色器里乘火色和一个闪烁系数 —— 整间屋子的火光一起呼吸，不用实时灯。
5. **镜面**：壁炉上那面镜子是真正的平面反射（镜像相机渲染到 SubViewport，按屏幕坐标横向翻转采样）。
6. **真实扫描 PBR 贴图**。原来的材质是 numpy 生成的程序化纹理，放到照片级标准下全是"塑料感"。这一版换成 ambientcg 上的 CC0 扫描贴图（伦敦黄砖 Bricks062、深胡桃 Wood062、旧橡木地板 WoodFloor051、灰泥 Concrete034、黑钢 Metal036、亮金属 Metal049A），每张都带反照率 / 法线 / 粗糙度 / AO 四件套，砖的物理尺寸按扫描件实测反推（一层砖 65mm，贴图平铺 1.55m）。
7. **室内全景反射探针**。网页版的 Compatibility 渲染器没有 IBL，金属和玻璃就没法反出环境。用 Cycles 在房间中央烘一张等距柱状全景（render_reflect.py），引擎按菲涅尔加权采样它，黄铜酒泵、酒瓶、镜面这才有"这间屋子里的反射"，而不是常数灰。

### 对标是怎么做的

网页版永远追不平 Cycles：WebGL2 没有 SSAO、没有 SSR、没有体积雾、没有景深、没有 TAA。所以这一版的做法不是"硬追"，而是**先立靶子，再对表**：

- **靶子**是同机位、同镜头的 **Cycles 路径追踪参考渲染**（35mm / f4）。它代表"这间屋子被认真拍一张照片应该是什么样"。
- **对标**用同一坐标系的同一台相机：引擎端有 `--cshot=<机位>` / `?cshot=hero` 模式，相机位置与 Cycles 的 build_tavern.py 逐位对应（Blender xyz → Godot x,-z,y），连焦距都是同一支 54° 镜头。三联图因此可以逐像素叠着看。
- **判据**是客观摄影指标，不靠"我觉得像"：平均/中位亮度、1% 与 99% 分位、动态范围、**高光裁切率**、死黑率、平均饱和度、局部噪声 p90。

实测结果（hero 机位，同机位同镜头 54°）：

| 指标 | 旧引擎 v3 | 新引擎 v4 | Cycles 基准 |
|---|---|---|---|
| 平均亮度 | 0.171 | **0.282** | 0.272 |
| 中位亮度 | 0.115 | **0.228** | 0.206 |
| 动态范围 | 0.716 | 0.862 | 0.994 |
| 高光裁切率 | 0.000% | 0.000% | 1.605% |
| 死黑率 | 4.352% | **0.022%** | 0.012% |
| 平均饱和度 | 0.770 | 0.726 | 0.803 |
| 局部噪声 p90 | 0.0480 | 0.0357 | 0.0333 |

三张对照图在 preview/bench_hero.png（三联 + 指标表）、preview/bench_hero_zoom.png（200% 放大），bar 机位同理。**还差的**：

1. **高光顶端差一截**（p99 0.875 vs 0.998）。WebGL2 没有物理高光模型，灯罩是发光贴片而不是光源，撑不起基准里那 1.6% 的高光。
2. **酒瓶还是"色卡"**。Compatibility 渲染器没有透射与折射，玻璃是着色器伪造的（酒液 + 菲涅尔边 + 环境反射），近看能糊弄，远看还是塑料感。
3. **完全没有景深**。参考渲染用 35mm f4，网页版所有东西都是清晰的。
4. **反射只有壁炉那面镜子是实时的**，背景柜和金属件靠预烘的室内全景近似，房间两端的金属反的东西并不完全对应。
5. **引擎的曝光常数 4.3 是按基准反推出来的**，不是推导出来的。引擎与 Cycles 之间差的那一档（量级接近 π）应该在烘焙 → 引擎的辐亮度约定里找根因：Cycles 的 Diffuse bake pass 到底输出辐照度还是辐照度/π，两边有没有差一个 1/π。这次是直接用曝光把中位亮度顶到基准（0.228 vs 0.206），没有逐项验证。

### 几个必须交代的技术细节

- **光照贴图是对数编码的**。这间屋子动态范围极大（灯下 30+，墙角 0.01），开方或 sRGB 编码都会在暗部留下色带。编码是 `t = log(1 + L/K) / log(1 + RANGE/K)`，着色器里 `L = K * (exp(t * LOGR) - 1)`。
- **降噪只在 UV 岛内做**（3×3 覆盖区中值 + 轻微高斯），岛外的空隙用邻域平均自己扩张 —— 烘焙自带的 margin 会把相邻岛的亮度糊进来。
- **法线贴图的漫反射细节**是估出来的：按 1/d² 估一个"主导光方向"，把扰动法线与几何法线的受光比乘回光照贴图。背光面不参与调制（那里只有间接光）。
- **金属在烘焙时临时当成非金属** —— 金属没有漫反射分量，直接烘 DIFFUSE 会得到一片黑。金属的漫反射由着色器用 EMISSION 伪造，高光交给实时灯。

## 素材从哪来

几何仍然全部由脚本生成（`bl_lib.py` / `bl_scene.py`），没有任何模型文件。**贴图换成了真实扫描素材** —— 上一版的程序化纹理（numpy 生成）放到照片级标准下全是塑料感，这是这一版最关键的一步。扫描件来自 ambientcg（CC0 授权，可商用）：

| 材质 | 扫描件 | 用在哪 |
|---|---|---|
| 伦敦黄砖 | Bricks062 | 壁炉墙、隔断墙 |
| 深胡桃 | Wood062 | 吧台面、墙板 |
| 旧橡木地板 | WoodFloor051 | 地面 |
| 橡木 | Wood095 | 桌子、长凳 |
| 灰泥 | Concrete034 | 墙面、天花 |
| 黑钢 | Metal036 | 灶架、栏杆 |
| 亮金属 | Metal049A | 水龙头、酒壶 |

外部模型（随项目提供，不在 ambientcg 里）：

| 模型 | 用在哪 |
|---|---|
| 啤酒泵（`project/models/beer_pump.glb`） | 吧台上那 4 个酒泵：黑铁柱身、白瓷压杆、弯嘴。程序化旋转体做不出这个形制，所以用外部模型，降面到 1 万面、立方体投影贴 UV 后接上项目材质 |
| 双轮马车（`assets/hansom_cab.glb`） | **待命**，见 `assets/README.md`。外面那条街还没做，先不进场景 |

每张都带反照率 / 法线 / 粗糙度 / AO 四件套（`convert_tex.py` 做尺寸与色调转换）。贴图同时接进 **Blender 材质**和 **Godot 着色器** —— 之前 Blender 只接了反照率，法线与粗糙度只在引擎端，所以离线渲染出来的参考图和引擎长得不一样；这一版两边接的是同一套。

仍保留程序化生成的：蚀刻玻璃、老镜子的镀银斑驳、火光贴图、锯末。

## 目录

    dream-crossroad/
    ├── README.md          本文件
    ├── HISTORY.md         历史考据（每条都标了对应建模）
    ├── preview/           四个机位的预览图
    ├── docs/              Web 构建（Pages 从这里发布）
    ├── assets/            待命资产（还没进场景的东西，见该目录的 README）
    └── project/           Godot 4.8 工程源码
        ├── project.godot
        ├── main.gd            载入 glb、按材质名套着色器、灯光 / 粒子 / 光柱 / 反射 / 相机 / 后期
        ├── walker.gd          第一人称走动 + 巡览路线 + 碰撞盒
        ├── hud.gd             虚拟摇杆、巡览切换按钮、中文字体
        ├── camrig.gd          固定机位（截图管线用）：缓慢漂移 + 拖动临时环视
        ├── fonts/hud_cjk.woff2  切好的中文子集（9.5 KB，Godot 自带字体没有中文字形）
        ├── models/beer_pump.glb 外部酒泵模型（降面 + 贴好 UV）
        ├── baked.gdshader     烘焙光照材质（对数解码 + 主导光方向的法线细节）
        ├── floor.gdshader     地板：烘焙光照 + 锯末
        ├── mirror.gdshader    镜面：平面反射 + 锈斑 + 全景环境反射
        ├── bottle.gdshader    酒瓶：真玻璃（酒液 + 菲涅尔边缘 + 环境反射）
        ├── glass.gdshader     蚀刻 / 磨砂玻璃
        ├── emis.gdshader      自发光（灯罩、烛火、余烬、街灯）
        ├── fire.gdshader      程序化火焰
        ├── shaft.gdshader     窗光光柱
        ├── post.gdshader      暗角 / 颗粒 / 色散 / 暗部抬升
        ├── tavern.glb         Blender 导出的场景（两套 UV）
        ├── textures/          程序化贴图 + 烘焙好的光照图
        └── blender/           生成这一切的脚本
            ├── fetch_tex.sh       拉 ambientcg 的 CC0 扫描贴图
            ├── convert_tex.py     扫描贴图 → 项目命名 + 色调校正
            ├── gen_textures.py    numpy 程序化贴图（玻璃 / 镜斑 / 火光）
            ├── bl_lib.py          几何库（图元 / 倒角 / UV）
            ├── bl_scene.py        整间酒馆的陈设
            ├── build_tavern.py    建模 + 展光照 UV + 导出 glb + Cycles 参考渲染
            ├── bake_lightmap.py   Cycles 烘焙
            ├── encode_lightmap.py 降噪 + 对数编码
            ├── render_reflect.py  烘室内全景反射探针
            ├── calib_pano.py      标定全景朝向（反解 u 常数）
            └── patch_imports.py   统一贴图导入参数

## 重新生成

    cd project/blender
    bash fetch_tex.sh                             # 拉 CC0 扫描贴图（可商用）
    python3 convert_tex.py                        # 扫描贴图 → 项目命名 + 色调
    python3 gen_textures.py                       # 程序化贴图（玻璃 / 镜斑 / 火光），约 1 分钟
    blender -b --python build_tavern.py            # 建模 + 展 UV + 导出 tavern.glb
    blender -b tavern.blend --python render_reflect.py -- --res 1024 --samples 32   # 全景反射探针
    blender -b tavern.blend --python bake_lightmap.py -- --atlas main  --res 2048 --samples 64
    blender -b tavern.blend --python bake_lightmap.py -- --atlas props --res 1024 --samples 64
    python3 encode_lightmap.py                    # 打印 LM 常量，回填 main.gd
    python3 patch_imports.py                      # 贴图导入参数（先跑一次 Godot --import）
    blender -b tavern.blend --python calib_pano.py && python3 ../tools/solve_pano.py   # 全景朝向标定

参考渲染（靶子）：

    blender -b tavern.blend --python build_tavern.py -- --preview --pres 1280 --samples 48 --shot=hero --shot=bar

烘焙是 CPU 路径追踪，2 核机器上主图集一遍约 50 分钟，全景探针约 12 分钟，参考渲染每张约 13 分钟。

## 渲染管线

- 网页版全程 **Compatibility（WebGL2）** —— 手机浏览器只能跑这个，Forward+ 的全局光照、SSAO、体积雾在网页上都没有；安卓 APP 走 **Mobile** 渲染器（Vulkan），线性 HDR 管线 + 辉光 + 2x MSAA，后期滤镜要按渲染器分开标定
- 正因为如此，全局光照改由 Cycles 离线烘焙；体积光改由加色面片伪造
- Web 导出固定 `thread_support=false`，不依赖 SharedArrayBuffer，任何静态托管都能跑
- 网页包体：`index.wasm` 32 MB + `index.pck` 27 MB（贴图用 WebP 有损，法线保持无损；这一版多了扫描贴图与酒泵模型）

## 已知不足

1. **没有人**（本次设定就是不做人），空酒馆缺少"刚有人喝过"的痕迹：打翻的杯子、椅子没推回去、烟灰缸里堆着烟头
2. 火焰是着色器面片，不是体积的；光柱是加色面片，不是体积雾
3. **引擎追不平 Cycles，这是渲染器的差距，不是素材的差距**：WebGL2 的 Compatibility 渲染器没有 SSAO、SSR、体积雾、景深、TAA。反射靠预烘全景近似（单点探针，房间两端的金属反的东西并不完全对应），景深完全没有 —— 参考渲染用的是 35mm f4，网页版所有东西都是清晰的
4. 只有壁炉那面镜子有真反射，背景柜那几面是暗玻璃（要多渲染一遍场景，手机上吃不消）
5. 光照是静态烘焙的：煤气灯不会随镜头产生高光以外的变化，炉火闪烁只是乘在贴图上的系数
6. 缺少声音：炉火噼啪、远处钟声、酒馆嘈杂 —— 这层对"真实感"的贡献可能比再加几件家具更大
7. 墙上还可以加更多维多利亚元素：烟斗、赛马画、时钟、菜单板
8. 酒瓶造型还是同一个模具换颜色（车削出来的轮廓），真玻璃已经有了，形状的差异只能靠几何重做
