# 1888 · 白教堂区酒馆

> Jack the Ripper 案发年代的东伦敦工人阶层酒馆（public bar）内景 · Godot 4.8 · 2026-12-25

## 在线预览

**https://gsvegetable.github.io/dream-crossroad/**

手机浏览器直接打开即可（带 PWA，可添加到主屏幕）。拖动屏幕可以临时环视，松手后镜头会自己漂回原来的构图 —— 固定机位，像一张会呼吸的照片。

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

## 画质是怎么来的

第一版是在 Godot 里用方块拼出来的、没有全局光照的屋子 —— 家具没有影子，墙角没有暗部，整间屋子一层均匀的橙色。那不是"差一点"，是方法不对。

现在这一版的做法换了：

1. **Blender 建模**（`project/blender/bl_scene.py`）。所有几何用代码生成，但该有的工艺都有：倒角、线脚（踢脚、挂镜线、檐口）、车削出来的酒瓶和灯座、旋转成型的酒桶。倒角不是为了好看 —— 没有倒角就没有高光，边缘就是一条死线。
2. **Cycles 路径追踪烘焙光照贴图**（`bake_lightmap.py`）。五盏煤气灯、炉火、窗外街灯的光在 Blender 里算好，烘进两张贴图（主图集 2048²，道具图集 1024²）。间接光、软阴影、墙角和桌下的暗部、炉火在地板上的橙色反光，全都是路径追踪的结果。
3. **Godot 只负责加载**。着色器把光照贴图乘上反照率输出，实时灯只贡献高光。运行时就是一次贴图采样，手机也跑得动。
4. **炉火闪烁**：炉火单独烘一遍存成灰度图，着色器里乘火色和一个闪烁系数 —— 整间屋子的火光一起呼吸，不用实时灯。
5. **镜面**：壁炉上那面镜子是真正的平面反射（镜像相机渲染到 SubViewport，按屏幕坐标横向翻转采样）。

### 几个必须交代的技术细节

- **光照贴图是对数编码的**。这间屋子动态范围极大（灯下 30+，墙角 0.01），开方或 sRGB 编码都会在暗部留下色带。编码是 `t = log(1 + L/K) / log(1 + RANGE/K)`，着色器里 `L = K * (exp(t * LOGR) - 1)`。
- **降噪只在 UV 岛内做**（3×3 覆盖区中值 + 轻微高斯），岛外的空隙用邻域平均自己扩张 —— 烘焙自带的 margin 会把相邻岛的亮度糊进来。
- **法线贴图的漫反射细节**是估出来的：按 1/d² 估一个"主导光方向"，把扰动法线与几何法线的受光比乘回光照贴图。背光面不参与调制（那里只有间接光）。
- **金属在烘焙时临时当成非金属** —— 金属没有漫反射分量，直接烘 DIFFUSE 会得到一片黑。金属的漫反射由着色器用 EMISSION 伪造，高光交给实时灯。

## 全部资产程序化生成，零外部素材

没有任何模型或贴图文件。贴图由 numpy 生成（`gen_textures.py`），几何由 Blender 脚本生成，光照由 Cycles 烘焙。

| 资产 | 生成方式 |
|---|---|
| 地板裸木板 | 多层噪声 → 板缝下凹成法线 → 磨损处更光滑 |
| 桃花心木 / 墙板 / 橡木 | 同一套木纹生成器，按板宽与色调区分 |
| 灰泥墙 | 底噪 + 水渍 + 游走裂纹 |
| 砖 | 顺砌错缝 + 灰缝 + 逐块色差 + 烟熏渐变 |
| 蚀刻玻璃 | 程序绘制金色描边 + 酸蚀脏污 |
| 老镜子 | 镀银斑驳；壁炉那面带平面反射，背景柜那几面是暗玻璃 |
| 酒瓶 / 酒泵 / 吊灯 / 酒桶 | Blender 车削（lathe）与旋转成型 |

## 目录

    dream-crossroad/
    ├── README.md          本文件
    ├── HISTORY.md         历史考据（每条都标了对应建模）
    ├── preview/           四个机位的预览图
    ├── docs/              Web 构建（Pages 从这里发布）
    └── project/           Godot 4.8 工程源码
        ├── project.godot
        ├── main.gd            载入 glb、按材质名套着色器、灯光 / 粒子 / 光柱 / 反射 / 相机 / 后期
        ├── camrig.gd          固定机位：缓慢漂移 + 拖动临时环视
        ├── baked.gdshader     烘焙光照材质（对数解码 + 主导光方向的法线细节）
        ├── floor.gdshader     地板：烘焙光照 + 锯末
        ├── mirror.gdshader    镜面：平面反射 + 锈斑
        ├── glass.gdshader     蚀刻 / 磨砂玻璃
        ├── emis.gdshader      自发光（灯罩、烛火、余烬、街灯）
        ├── fire.gdshader      程序化火焰
        ├── shaft.gdshader     窗光光柱
        ├── post.gdshader      暗角 / 颗粒 / 色散 / 暗部抬升
        ├── tavern.glb         Blender 导出的场景（两套 UV）
        ├── textures/          程序化贴图 + 烘焙好的光照图
        └── blender/           生成这一切的脚本
            ├── gen_textures.py    numpy 贴图
            ├── bl_lib.py          几何库（图元 / 倒角 / UV）
            ├── bl_scene.py        整间酒馆的陈设
            ├── build_tavern.py    建模 + 展光照 UV + 导出 glb
            ├── bake_lightmap.py   Cycles 烘焙
            ├── encode_lightmap.py 降噪 + 对数编码
            └── patch_imports.py   统一贴图导入参数

## 重新生成

    cd project/blender
    python3 gen_textures.py                       # 38 张贴图，约 1 分钟
    blender -b --python build_tavern.py            # 建模 + 展 UV + 导出 tavern.glb
    blender -b tavern.blend --python bake_lightmap.py -- --atlas main  --res 2048 --samples 64
    blender -b tavern.blend --python bake_lightmap.py -- --atlas props --res 1024 --samples 64
    python3 encode_lightmap.py                    # 打印 LM 常量，回填 main.gd
    python3 patch_imports.py                      # 贴图导入参数（先跑一次 Godot --import）

烘焙是 CPU 路径追踪，2 核机器上主图集一遍约 16 分钟。

## 渲染管线

- 全程 **Compatibility（WebGL2）** —— 手机浏览器只能跑这个，Forward+ 的全局光照、SSAO、体积雾在网页上都没有
- 正因为如此，全局光照改由 Cycles 离线烘焙；体积光改由加色面片伪造
- Web 导出固定 `thread_support=false`，不依赖 SharedArrayBuffer，任何静态托管都能跑
- 网页包体：`index.wasm` 32 MB + `index.pck` 20 MB（贴图用 WebP 有损，法线保持无损）

## 已知不足

1. **没有人**（本次设定就是不做人），空酒馆缺少"刚有人喝过"的痕迹：打翻的杯子、椅子没推回去、烟灰缸里堆着烟头
2. 火焰是着色器面片，不是体积的；光柱是加色面片，不是体积雾
3. 只有壁炉那面镜子有真反射，背景柜那几面是暗玻璃（要多渲染一遍场景，手机上吃不消）
4. 光照是静态烘焙的：煤气灯不会随镜头产生高光以外的变化，炉火闪烁只是乘在贴图上的系数
5. 缺少声音：炉火噼啪、远处钟声、酒馆嘈杂 —— 这层对"真实感"的贡献可能比再加几件家具更大
6. 墙上还可以加更多维多利亚元素：烟斗、赛马画、时钟、菜单板
