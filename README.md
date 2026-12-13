# STM32N6 + YOLO：在 MCU 上跑目标检测

> 学习记录 · 2026-11 起 · 🚧 进行中

[中文](#中文) · [English](#english)

---

## 中文

把 YOLO 目标检测模型训练好、量化压缩，部署到 STM32N6 的 NPU 上，测出真实的帧率和功耗。

**这不是产品，是学习过程。** 代码边学边加，所以这个仓库的提交历史本身就是进度条。

### 为什么做

- 在 MCU 上跑视觉模型，是这两年少有的「能把嵌入式经验用上新地方」的方向
- 我熟悉寄存器、时钟、DMA 这一层，缺的是模型训练和量化那一半
- 想把「能跑」和「跑得好」之间的差距，用实测数据量出来

### 路线图

| 阶段 | 内容 | 状态 |
| :--- | :--- | :--- |
| 0. 环境 | 开发板、工具链、ST Edge AI 跑通 | ✅ 全部打通（CubeIDE 1.17 / CubeProgrammer 2.22 / ST Edge AI 4.1） |
| 1. 基线 | PC 上跑通 YOLO 推理，固定数据集与指标 | ✅ mAP50 0.575 |
| 2. 量化 | INT8 量化，量出精度损失 | ✅ 12.04 → 3.34 MB，mAP50 0.551（QInt8） |
| 3. 部署 | 模型转换、烧录，在板子上跑出第一帧结果 | ✅ **YOLOv8n（预训练+微调）上板：98 ms / 10 FPS**（出厂 demo 225 ms / 4.29 FPS） |
| 4. 实测 | 帧率、内存占用、功耗 | 🚧 帧率/CPU/**内存已完成**（见 [内存报告](docs/13-memory-report.md)）；**功耗待测**（缺仪器） |
| 5. 优化 | 分辨率、算子替换、双缓冲 | 🚧 后处理已优化 44×，板端待测 |

> **模型演进**（阶段 1~3 换过四代，详见 [04-baseline-pipeline.md](docs/04-baseline-pipeline.md) §7）：
> 自训 61 张（mAP 0.575）→ 加随机负样本（更差）→ 加硬负样本（过拟合，误检 138 框）
> → **预训练 COCO 权重 + 少量数据微调（误检 10 框、召回 48%，当前部署的就是这版）**。
拆解与验收标准见 [docs/00-roadmap.md](docs/00-roadmap.md)，当前进展与交接见 [docs/08-handoff.md](docs/08-handoff.md)，
时间排期见 [docs/10-plan.md](docs/10-plan.md)。

### 目录

```
src/        固件代码
notebooks/  训练、量化、评估脚本
tools/      PC 侧可复现脚本（环境自检、分辨率对比、模型导出）
configs/    数据集与量化配置模板
models/     模型产物（大文件不入库）
docs/       路线图与学习笔记
assets/     图片、波形、实测截图
```

### 环境

路径约定、版本矩阵与逐步验收命令见 [docs/02-env-setup.md](docs/02-env-setup.md)。

| 组件 | 版本 |
| :--- | :--- |
| 开发板 | 正点原子 ATK-CNN647B（STM32N647X0HxQ） |
| 摄像头 | IMX335（已跑通，DCMIPP → NPU → LCD 全链路） |
| STM32CubeIDE | 1.17.0（已装 `D:\ST`） |
| STM32CubeProgrammer | 2.22.0（已装 `D:\ST`） |
| ST Edge AI Core | 4.1.0（已装于 `D:\ST\STEdgeAI\4.1`） |
| Python | 3.12.16（uv，已装于 `D:\STM32N6\py\yolo312`） |

### 文档

**路线与记录**：[路线图](docs/00-roadmap.md) · [三周排期](docs/10-plan.md) · [术语入门](docs/11-concepts.md) · [踩坑记录](docs/09-pitfalls.md) · [交接摘要](docs/08-handoff.md)

**项目复盘**：[**完整流程复盘**](docs/14-retrospective.md)（五阶段 + 四个关键决策 + 教训 + 如果重来一次）

**复刻流程**：[复刻清单](docs/12-replication-checklist.md)（训练 → 量化 → 模型转换 → 烧录 → 验收，10 个环节）

**实测报告**：[内存实测](docs/13-memory-report.md)（Flash/RAM/NPU/HyperRAM 全量数据 + 栈水位实测）

**深度记录**（实测数据与逐项验证）：[资产盘点](docs/01-assets.md) · [环境细节](docs/02-env-setup.md) · [Flash/SRAM 地图](docs/03-n6-deploy-notes.md) · [基线](docs/04-baseline-pipeline.md) · [量化](docs/05-quantization.md) · [固件解码](docs/06-firmware-decode.md) · [部署手册](docs/07-deployment-runbook.md) · [交接](docs/08-handoff.md)

### 说明

个人学习项目，不保证工程质量，也不保证能直接用在产品上。

---

## English

Train a YOLO detector, quantize it, and deploy it to the NPU on an STM32N6 — then measure the real frame rate and power draw.

**This is a learning log, not a product.** Code is added as I go, so the commit history itself is the progress bar.

### Roadmap

| Phase | Content | Status |
| :--- | :--- | :--- |
| 0. Setup | Board, toolchain, ST Edge AI working | ✅ CubeIDE 1.17 / CubeProgrammer 2.22 / ST Edge AI 4.1 |
| 1. Baseline | YOLO inference on PC, fixed dataset and metrics | ✅ mAP50 0.575 |
| 2. Quantize | INT8 quantization, measure accuracy loss | ✅ 12.04 → 3.34 MB, mAP50 0.551 |
| 3. Deploy | Convert the model, flash it, get the first frame | ✅ **98 ms/frame, 10 FPS on board** (factory demo: 225 ms / 4.29 FPS) |
| 4. Measure | Frame rate, memory footprint, power | 🚧 FPS/CPU done; memory and power pending |
| 5. Optimize | Resolution, operator replacement, double buffering | 🚧 postprocess 44× faster; 320-px comparison pending |

Details and acceptance criteria: [docs/00-roadmap.md](docs/00-roadmap.md). Handoff: [docs/08-handoff.md](docs/08-handoff.md).

### Layout

```
src/        firmware
notebooks/  training, quantization, evaluation scripts
tools/      reproducible PC-side scripts (env check, resolution sweep, export)
configs/    dataset and quantization config templates
models/     model artifacts (large files are not committed)
docs/       roadmap and study notes
assets/     images, waveforms, measurements
```

### Docs

[Roadmap](docs/00-roadmap.md) · [Plan](docs/10-plan.md) · [Pitfalls](docs/09-pitfalls.md) · [Handoff](docs/08-handoff.md)
