# Godot C# 游戏项目工程规范 v1.0

## 目录

1. [目标与适用范围](#目标与适用范围)
2. [运行时架构](#运行时架构)
3. [项目目录](#项目目录)
4. [目录职责](#目录职责)
5. [Git 管理](#git-管理)
6. [C# 编码规则](#c-编码规则)
7. [模块与组件设计](#模块与组件设计)
8. [Godot C# 规则](#godot-c-规则)
9. [智能体执行清单](#智能体执行清单)

## 目标与适用范围

本规范用于约束 Godot C# 游戏项目的工程结构、代码风格、模块设计和 Git
管理。目标是保持高内聚、低耦合和模块化，提升项目的长期维护能力以及 AI
智能体生成代码的质量。

## 运行时架构

下图表达脚本的运行时职责与调用方向，不代表文件夹嵌套关系：

```text
GameMain
  |
  v
GameManager
  |
  +---- Gameplay
  +---- Framework
  +---- UI

Data
Assets
```

职责：

- `GameMain`：游戏启动入口、初始化流程、核心管理对象的创建。
- `GameManager`：生命周期协调、模块初始化、全局服务管理。
- `Gameplay`：具体游戏规则与玩法行为。
- `Framework`：事件、对象池、存档、资源和网络等基础能力。
- `UI`：窗口、组件和界面控制。
- `Data`：配置、表格、本地化、存档和运行时数据。
- `Assets`：Godot 资源。

禁止让 `GameMain` 或 `GameManager` 承担具体业务逻辑。

## 项目目录

```text
ProjectRoot/
├── Src/
├── Data/
├── Assets/
├── Scene/
├── Test/
├── addons/
├── ProjectSettings/
├── README.md
└── .gitignore
```

所有 C# 脚本必须位于 `Src/`：

```text
Src/
├── Entry/
│   ├── GameMain.cs
│   └── GameManager.cs
├── Gameplay/
│   ├── Player/
│   ├── Combat/
│   ├── Inventory/
│   ├── World/
│   └── AI/
├── Framework/
│   ├── Event/
│   ├── Pool/
│   ├── Save/
│   ├── Resource/
│   └── Network/
├── UI/
│   ├── Window/
│   ├── Component/
│   └── Controller/
├── Utility/
└── Editor/
```

数据、资源、场景和测试目录：

```text
Data/
├── Config/
├── Tables/
├── Localization/
├── Save/
└── Runtime/

Assets/
├── Prefab/
├── Image/
│   ├── Texture/
│   └── Icon/
├── Audio/
│   ├── BGM/
│   ├── SFX/
│   ├── UI/
│   ├── Voice/
│   └── Ambient/
├── Material/
├── Animation/
├── Font/
└── Shader/

Scene/
├── Main/
├── Level/
├── UI/
└── Test/

Test/
├── Unit/
├── Integration/
├── Performance/
└── Temporary/
```

插件目录：

```text
addons/
└── plugin_name/
    ├── plugin.cfg
    ├── Scripts/
    └── Assets/
```

## 目录职责

- `Entry` 只负责启动与装配。
- `Gameplay` 存放游戏逻辑。
- `Framework` 存放可复用的基础能力。
- `UI` 存放窗口、可复用界面组件和界面控制器。
- `Data` 与 `Assets` 平级，只保存数据，不包含业务逻辑。
- `Assets` 只保存 Godot 资源。
- `Scene` 独立管理场景，不放入 `Assets`。
- `Test/Unit` 存放单元测试。
- `Test/Integration` 存放系统组合测试。
- `Test/Performance` 存放性能测试。
- `Test/Temporary` 只存放临时测试，不得提交。

## Git 管理

必须提交：

```text
Src/
Data/
Assets/
Scene/
addons/
ProjectSettings/
Test/Unit/
Test/Integration/
```

禁止提交：

```text
.godot/
.import/
.cache/
.tmp/
Test/Temporary/
```

## C# 编码规则

命名：

- 类名使用 `PascalCase`，例如 `PlayerController`、`WorldManager` 和
  `InventorySystem`。
- 文件名必须和主要类一致，例如 `PlayerController.cs`。
- 私有字段使用 `camelCase`，例如 `private int playerHealth;`。
- 公共属性使用 `PascalCase`，例如 `public int PlayerHealth { get; }`。
- 方法使用 `PascalCase`，例如 `CalculateDamage()` 和 `LoadSaveData()`。

类成员按以下顺序排列：

1. 常量
2. 静态字段
3. 实例字段
4. Godot 生命周期方法
5. 公共方法
6. 受保护方法
7. 私有方法

复杂逻辑的注释应解释设计原因、约束或未采用其他方案的原因：

```csharp
// 使用对象池避免大量实体生成导致 GC 压力。
// 战斗场景可能同时存在 500 个以上的实体。
```

不要用注释复述显而易见的代码：

```csharp
// 不要写“count 增加”这类注释。
count++;
```

## 模块与组件设计

禁止 UI 直接依赖战斗等玩法模块的内部实现。优先通过接口、事件或消息总线通信：

```text
UI
 |
EventBus
 |
Gameplay System
```

解耦手段的优先顺序：

1. 接口
2. 事件
3. 消息总线

避免让 `PlayerController` 同时实现移动、攻击、背包、任务和装备等所有职责。
推荐拆分为聚焦组件：

```text
Player
├── MovementComponent
├── CombatComponent
├── InventoryComponent
└── QuestComponent
```

同时避免万能管理器、全局变量滥用和不必要的跨模块依赖。

## Godot C# 规则

常用生命周期方法：

```text
_EnterTree()
_Ready()
_Process()
_PhysicsProcess()
_ExitTree()
```

- 不要在 C# 构造函数中访问 Godot 节点。
- 静态数据使用 `Resource`。
- 运行时状态使用普通 C# 类。
- 使用 `PackedScene` 作为 Prefab。
- 避免在代码中硬编码资源或场景路径。

## 智能体执行清单

生成或修改代码时必须：

- 遵守目录结构和命名规则。
- 保持模块独立和职责聚焦。
- 添加解释设计原因的必要注释。
- 避免万能 Manager 和全局变量滥用。
- 优先采用模块化与组件化设计。
- 验证 Git 忽略规则不跟踪缓存与临时测试。

最终目标是让项目保持高内聚、低耦合、可维护和可扩展。
