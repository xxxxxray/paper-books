# AME-2 论文符号表（SYMBOLS）

> 本文件登记 `paper/rl/ame-2` 分支使用的全部数学符号。唯一性规则见 [`WRITING_SPEC.md`](./WRITING_SPEC.md) §2；同一符号在全书正文、TikZ 图与 Python 图中仅表达唯一含义。

| 符号 | 维度 / 类型 | 含义 | 原论文记号 | 首次出现 |
| :--- | :---------: | :--- | :--------- | :------- |
| $t$ | $\mathbb{N}$ | 离散策略决策步序号（与控制周期 $d\tau$ 对应，观测与动作同频） | $t$ | 第 1 章 §1.2 |
| $k,\,T_{\mathrm{hist}}$ | $\mathbb{N}_+,\,\mathbb{R}_{>0}$ | 历史观测回看步数与物理时间跨度 $T_{\mathrm{hist}} = k\cdot d\tau$ | — | 第 1 章 §1.2 |
| $\bm{s}_t$ | $\mathcal{S}$ | POMDP 第 $t$ 步环境真实状态 | — | 第 1 章 §1.2 |
| $\bm{o}_t$ | $\mathcal{O}$ | 第 $t$ 步智能体接收到的部分观测 | — | 第 1 章 §1.2 |
| $\bm{a}_t$ | $\mathbb{R}^{n_j}$ | 第 $t$ 步策略输出的动作（关节 PD 目标位置） | $a,\, a_t$ | 第 1 章 §1.1 |
| $r_t$ | $\mathbb{R}$ | 第 $t$ 步标量即时奖励 | $r$ | 第 1 章 §1.2 |
| $\gamma$ | $(0,1)$ | 强化学习折扣因子（本文取 $0.99$） | $\gamma$ | 第 1 章 §1.2 |
| $\lambda_{\mathrm{gae}}$ | $(0,1)$ | 广义优势估计（GAE）衰减系数（本文取 $0.95$） | $\lambda$ | 第 1 章 §1.2 |
| $\pi_{\bm{\theta}}(\bm{a}_t\mid \bm{o}_t)$ | 概率分布 | 参数为 $\bm{\theta}$ 的策略网络（Actor） | — | 第 1 章 §1.2 |
| $V_{\bm{\phi}}(\bm{s}_t)$ | $\mathbb{R}$ | 参数为 $\bm{\phi}$ 的状态价值函数网络（Critic） | — | 第 1 章 §1.2 |
| $\hat{A}_t$ | $\mathbb{R}$ | 第 $t$ 步广义优势函数估计值 | — | 第 1 章 §1.2 |
| $\rho_t(\bm{\theta})$ | $\mathbb{R}_{>0}$ | PPO 重要性采样概率比 $\pi_{\bm{\theta}}/\pi_{\bm{\theta}_{\mathrm{old}}}$ | — | 第 1 章 §1.2 |
| $\epsilon_{\mathrm{clip}}$ | $\mathbb{R}_{>0}$ | PPO 代理目标裁剪阈值（本文取 $0.2$） | — | 第 1 章 §1.2 |
| $n_j$ | $\mathbb{N}_+$ | 机器人主动关节自由度数 | — | 第 1 章 §1.1 |
| $\bm{q},\,\dot{\bm{q}},\,\ddot{\bm{q}}$ | $\mathbb{R}^{n_j}$ | 关节位置、关节角速度与关节角加速度 | $q,\,\dot{q},\,\ddot{q}$ | 第 1 章 §1.1 |
| $\bm{\tau}_j$ | $\mathbb{R}^{n_j}$ | 关节驱动力矩向量（第 $j$ 维记为 $\tau_j$） | $\tau,\,\tau_j$ | 第 1 章 §1.1 |
| $K_p,\,K_d$ | $\mathbb{R}_{>0}$ | 关节 PD 控制器比例与微分增益 | — | 第 1 章 §1.1 |
| $d\tau$ | $\mathbb{R}_{>0}$ | 策略控制周期（$0.02\,\mathrm{s}$，对应 $50\,\mathrm{Hz}$） | $d\tau$ | 第 1 章 §1.1 |
| $\bm{v}_b,\,\bm{\omega}_b$ | $\mathbb{R}^3$ | 基座坐标系下的基座线速度与角速度 | $v_b,\,\omega_b$ | 第 1 章 §1.1 |
| $\bm{g}_b$ | $\mathbb{R}^3$ | 单位重力向量在基座坐标系下的投影 | $g_b$ | 第 1 章 §1.1 |
| $\bm{c}$ | 向量 | 目标到达指令（相对目标位置、偏航角等） | $c$ | 第 1 章 §1.1 |
| $\bm{o}_{\mathrm{prop}}$ | $\mathbb{R}^{d_{\mathrm{prop}}}$ | 本体感知观测向量 | — | 第 1 章 §1.1 |
| $\bm{e}_{\mathrm{PE}}$ | $\mathbb{R}^{d_{\mathrm{PE}}}$ | 本体感知编码向量（Proprioception Embedding） | — | 第 3 章 §3.2 |
| $L,\,W$ | $\mathbb{N}_+$ | 策略输入自中心高程栅格的长与宽（栅格数） | $L,\,W$ | 第 3 章 §3.2 |
| $d_{\mathrm{map}}$ | $\{3,4\}$ | 单栅格地图特征维度（教师为 $3$，学生为 $4$） | $d_{\mathrm{map}}$ | 第 3 章 §3.2 |
| $\bm{Q},\,\bm{K},\,\bm{V}_{\mathrm{att}}$ | 矩阵 | 注意力机制的查询（Query）、键（Key）与值（Value）矩阵 | — | 第 2 章 §2.2 |
| $d_k$ | $\mathbb{N}_+$ | 单个注意力头的键/查询维度 | — | 第 2 章 §2.2 |
| $\bm{f}_{\mathrm{loc}}$ | $\mathbb{R}^{(LW)\times d_f}$ | 逐点局部地形特征矩阵 | — | 第 3 章 §3.2 |
| $\bm{f}_{\mathrm{glob}}$ | $\mathbb{R}^{d_f}$ | 经最大池化得到的全局地形上下文特征向量 | — | 第 3 章 §3.2 |
| $\bm{e}_{\mathrm{map}}$ | $\mathbb{R}^{d_{\mathrm{map\_emb}}}$ | AME-2 编码器输出的最终地图表征向量 | — | 第 3 章 §3.2 |
| $d_{xy},\,d_{\mathrm{yaw}}$ | $\mathbb{R}_{\ge 0}$ | 机器人到目标的水平欧氏距离与偏航角误差 | $d_{xy},\,d_{\mathrm{yaw}}$ | 第 3 章 §3.4 |
| $t_{\mathrm{left}}$ | $\mathbb{R}_{\ge 0}$ | 当前回合剩余时间 | $t_{\mathrm{left}}$ | 第 3 章 §3.4 |
| $t_{\mathrm{mask}}(T)$ | $\mathbb{R}_{\ge 0}$ | 末段 $T$ 秒时间掩码函数 $\frac{1}{T}\mathbf{1}(t_{\mathrm{left}}<T)$ | $t_{\mathrm{mask}}(T)$ | 第 3 章 §3.4 |
| $\theta_{v_b,\mathrm{goal}}$ | $[0,\pi]$ | 基座水平速度与指向目标向量之间的夹角 | $\theta_{v_b,\mathrm{goal}}$ | 第 3 章 §3.4 |
| $F_{\mathrm{con}},\,G$ | $\mathbb{R}_{\ge 0}$ | 机器人连杆接触力与整机重力 | $F_{\mathrm{con}},\,G$ | 第 3 章 §3.4 |
| $\bm{X},\,\bm{Y}$ | $\mathbb{R}^{H\times W}$ | 建图网络输入的含噪局部高程栅格与真值高程标签 | $X,\,Y$ | 第 2 章 §2.3 |
| $\hat{\mu}(\bm{X}),\,\hat{\sigma}^2(\bm{X})$ | $\mathbb{R}^{H\times W}$ | 建图网络预测的逐栅格高程均值与方差（不确定性） | $\hat{\mu}(X),\,\hat{\sigma}^2(X)$ | 第 2 章 §2.3 |
| $\mathrm{sg}[\cdot]$ | 算子 | 停止梯度（Stop-Gradient）算子 | $\mathrm{sg}[\cdot]$ | 第 2 章 §2.3 |
| $L_\beta$ | $\mathbb{R}$ | $\beta$-NLL 损失函数（本文取 $\beta=0.5$） | $L_{0.5}$ | 第 2 章 §2.3 |
| $B,\,\mathrm{TV}(\bm{Y}_b),\,w_b$ | $\mathbb{N}_+,\,\mathbb{R}_{\ge 0}$ | 建图训练批次样本总数（Batch Size）、第 $b$ 个样本的全变差与归一化权重 | $B,\,\mathrm{TV}(Y_b),\,w_b$ | 第 2 章 §2.3 |
| $\mathcal{M}$ | 2D 双层栅格 | 全局高程地图（含高程层与方差层） | $\mathcal{M}$ | 第 4 章 §4.2 |
| $(h_t,\,\sigma_t^2)$ | $\mathbb{R}\times\mathbb{R}_{>0}$ | 当前帧局部预测投影到全局栅格 $(u,v)$ 的高程与方差 | $h_t,\,\sigma_t^2$ | 第 4 章 §4.2 |
| $(h_{\mathrm{prior}},\,\sigma_{\mathrm{prior}}^2)$ | $\mathbb{R}\times\mathbb{R}_{>0}$ | 全局栅格 $(u,v)$ 融合前的先验高程与先验方差 | $h_{prior},\,\sigma^2_{prior}$ | 第 4 章 §4.2 |
| $\hat{\sigma}_t^2$ | $\mathbb{R}_{>0}$ | 受先验下界约束的有效观测方差 $\max(\sigma_t^2,0.5\sigma_{\mathrm{prior}}^2)$ | $\hat{\sigma}_t^2$ | 第 4 章 §4.2 |
| $p_{\mathrm{win}}$ | $(0,1)$ | 概率胜者为王融合中的新观测覆盖概率 | $p_{\mathrm{win}}$ | 第 4 章 §4.2 |
| $\xi$ | $[0,1]$ | 均匀分布随机采样变量 $\xi\sim\mathcal{U}[0,1]$ | $\xi$ | 第 4 章 §4.2 |
