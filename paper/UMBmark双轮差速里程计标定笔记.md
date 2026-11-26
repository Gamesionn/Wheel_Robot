# 双轮差速机器人里程计标定笔记

Borenstein 与 Feng 在 1996 年提出了 UMBmark 双向方形实验。它用顺、逆时针绕行的终点偏差估算**有效轮距**与**左右轮有效直径比**。两项修正都写入软件，标定完成后用同一条路线复测。

## 1. 误差来自哪里

| 误差来源 | 实际表现 | 标定参数 |
|---|---|---|
| 平均轮径偏差 | 两轮每转一圈对应的平均行程偏大或偏小，里程计距离有比例误差 | 平均有效轮径 $D_a$ |
| A 类误差：有效轮距偏差 | 左转和右转时，实际转角的绝对值都偏大或都偏小 | 有效轮距 $b$ |
| B 类误差：左右轮径不等 | 两轮编码器转数相同，实际行程不同，车总向自身的同一侧弯 | 右左轮径比 $E_d=D_R/D_L$ |

单向绕行时，直边上积累的偏航可能恰好补偿拐角的转角误差。反向绕行后，两类误差对终点的贡献以不同方式变化，于是可以分开求解。打滑和地面不平仍会让各次终点散开。

## 2. 怎样采集标定数据

1. **先校直行距离比例。** 在平整地面上低速走一段尽量直的路线，测量实际走过的距离 $S_{\rm real}$，并记录轮里程计的累计距离 $S_{\rm odom}$。将当前平均轮径乘上 $S_{\rm real}/S_{\rm odom}$。例如实走 4.00 m、里程计累计 3.92 m，平均轮径乘以 $1.0204$。若车明显走弧线，应测轨迹长度，避免把起终点直线距离当成实际行程。
2. **固定起始坐标。** 以两驱动轮连线的中点为位置参考，标记起点和起始朝向。车头初始朝向是 $+x$，车身左侧是 $+y$。两个绕行方向都使用同一套坐标。
3. **沿正方形双向绕行。** 从相同位姿出发，按轮编码器里程计执行「前进 $L$ → 停稳 → 原地转 $90^\circ$」，一圈重复四次，包含最后一次转向。论文采用 $L=4\,\mathrm{m}$，直行速度约 $0.2\,\mathrm{m/s}$。顺时针（CW）每次右转，逆时针（CCW）每次左转，各测 5 次。转角由轮编码器判断，以便保留待测的轮里程计误差。
4. **测真实终点。** 用卷尺、地面坐标标记或外部定位测量真实终点，再减去该圈轮里程计报告的终点。记录带符号的 $\delta x=x_{\rm 实测}-x_{\rm 里程计}$ 与 $\delta y=y_{\rm 实测}-y_{\rm 里程计}$。在同一方向内对 5 次记录分别求平均，得到 $(\bar x_{\rm CW},\bar y_{\rm CW})$ 和 $(\bar x_{\rm CCW},\bar y_{\rm CCW})$。

## 3. 论文如何从终点偏差推出两种误差

以下角度用弧度，长度用米。论文先分别推导两类误差，再在小角度条件下将其一阶影响相加。

### A 类误差：每个拐角少转 $\alpha$

$\alpha>0$ 表示名义上转 $\pi/2$，实际只转 $\pi/2-\alpha$。以逆时针为例，四条直边的行进方向依次为 $0$、$\pi/2-\alpha$、$\pi-2\alpha$、$3\pi/2-3\alpha$。把各段位移投影到 $x$ 轴并相加：

$$
x_{\rm CCW,A}
=L+L\sin\alpha-L\cos(2\alpha)-L\sin(3\alpha)
\approx -2L\alpha.
$$

第二条边产生约 $+L\alpha$ 的额外投影，第四条边产生约 $-3L\alpha$ 的额外投影。顺时针的 A 类轨迹关于 $x$ 轴镜像，因此 $x_{\rm CW,A}$ 也是 $-2L\alpha$。

### B 类误差：每条直边偏航 $\beta$

$\beta>0$ 表示在名义直行时向左偏航。当两轮转数相同但右轮较大，车就会走一段浅圆弧。每段圆弧使车头转过 $\beta$，其起终点连线平行于圆弧中点的切线，所以这一段位移的方向相对于进入圆弧时的车头朝向偏了 $\beta/2$。

以逆时针为例，第二段开始时已经累积 $\beta$，再加上本段的 $\beta/2$，位移方向比理想方向多转 $3\beta/2$。第四段的对应值是 $7\beta/2$。四段的 $x$ 投影相加：

$$
x_{\rm CCW,B}\approx L-\frac{3L\beta}{2}-L+\frac{7L\beta}{2}
=2L\beta.
$$

顺时针绕行时，车在直边上仍向左偏航，但第二、第四段沿 $x$ 的一阶投影变化翻号，因此 $x_{\rm CW,B}\approx-2L\beta$。

### 顺逆时针联立

$$
\begin{aligned}
\bar x_{\rm CW}&\approx-2L\alpha-2L\beta,\\
\bar x_{\rm CCW}&\approx-2L\alpha+2L\beta.
\end{aligned}
$$

相加消去直行偏航项，相减消去转角误差项：

$$
\alpha=-\frac{\bar x_{\rm CW}+\bar x_{\rm CCW}}{4L},
\qquad
\beta=\frac{\bar x_{\rm CCW}-\bar x_{\rm CW}}{4L}.
$$

论文也给出 $y$ 方向的估算式，可用来检查实测结果是否符合小角度模型和坐标约定：

$$
\alpha\approx\frac{\bar y_{\rm CCW}-\bar y_{\rm CW}}{4L},
\qquad
\beta\approx-\frac{\bar y_{\rm CW}+\bar y_{\rm CCW}}{4L}.
$$

## 4. 怎样换成软件参数

### 有效轮距

原地旋转时，两轮行程差的绝对值等于有效轮距乘以转角的绝对值。对同一次转向，软件参数对应名义转角 $\pi/2$，实际轮距对应实际转角 $\pi/2-\alpha$。因此：

$$
b_{\rm old}\frac{\pi}{2}=b_{\rm new}\left(\frac{\pi}{2}-\alpha\right)
\quad\Longrightarrow\quad
b_{\rm new}=b_{\rm old}\frac{\pi/2}{\pi/2-\alpha}.
$$

如果两边都少转，$\alpha>0$，应增大软件里的轮距。

### 轮径比和左右轮径

把名义直边近似为弦长 $L$、转过角度 $\beta$ 的圆弧。按论文的符号约定取带符号的曲率半径 $R=(L/2)/\sin(\beta/2)$。向左弯时，右轮走外弧，左轮走内弧，两轮扫过相同角度，行程比为 $(R+b/2)/(R-b/2)$。标定直边上两轮按相同转数运行，所以行程比就是有效轮径比。用校正后的轮距 $b_{\rm new}$，可以把式子改写为：

$$
q=\frac{b_{\rm new}}{L}\sin\frac{\beta}{2},
\qquad
E_d=\frac{D_R}{D_L}=\frac{1+q}{1-q}.
$$

当 $\beta=0$ 时，这个写法直接给出 $E_d=1$。

**轮径比只有一个方程。** 要解出两个轮径，再加入已经从直行距离标定得到的平均轮径 $D_a$：

$$
D_L+D_R=2D_a,
\qquad
D_R=E_dD_L.
$$

把第二式代入第一式，得到：

$$
D_L=\frac{2}{1+E_d}D_a,\qquad
D_R=\frac{2E_d}{1+E_d}D_a.
$$

两轮各转一圈时，轮轴中点沿轨迹的行程是 $\pi(D_L+D_R)/2=\pi D_a$。因此，保持平均轮径就保留了之前标好的平均行程，同时可以改变两轮行程差来校正偏航。例如 $D_a=100$ mm、$E_d=1.02$，则 $D_L=99.01$ mm、$D_R=100.99$ mm。左右轮一减一增，平均值仍为 100 mm。

## 5. 算例与 ROS 2 参数

假设当前轮距为 300 mm，方形边长为 4 m，顺时针组平均 $x$ 偏差为 $-120$ mm，逆时针组为 $-40$ mm。代入后得到：

| 计算量 | 结果 |
|---|---:|
| 每个拐角少转的角度 $\alpha$ | $0.0100$ rad，约 $0.573^\circ$ |
| 更新后的有效轮距 | $301.92$ mm |
| 每条直边的左偏角 $\beta$ | $0.0050$ rad，约 $0.286^\circ$ |
| 左轮半径系数 $D_L/D_a$ | $0.99981$ |
| 右轮半径系数 $D_R/D_a$ | $1.00019$ |

如使用 ROS 2 的 `diff_drive_controller`，可将平均有效轮半径 $D_a/2$ 填入 `wheel_radius`，将两轮系数填入 `left_wheel_radius_multiplier` 与 `right_wheel_radius_multiplier`。本算例将 `wheel_separation` 设为 `0.30192` 米，并将 `wheel_separation_multiplier` 设为 `1.0`。也可以保留基准轮距 0.300 米并用倍率补偿。同一项轮距修正只应用一次。[ROS 2 Jazzy 差速控制器文档](https://control.ros.org/jazzy/doc/ros2_controllers/diff_drive_controller/doc/userdoc.html)

用新参数在相同条件下再各跑 5 次。分别比较两方向的平均终点偏差向量，再取其模长的较大值作为论文的系统误差指标：

$$
E_{\rm max,syst}
=\max\!\left(
\sqrt{\bar x_{\rm CW}^2+\bar y_{\rm CW}^2},
\sqrt{\bar x_{\rm CCW}^2+\bar y_{\rm CCW}^2}
\right).
$$

论文表 I 的第 7 组实验中，该指标从 423 mm 降到 66 mm，第二轮补偿后降到 20 mm。每组测量的散布也值得记录，它反映了重复摆放、打滑和测量噪声等带来的差异。

## 资料出处

Johann Borenstein and Liqiang Feng. *Measurement and Correction of Systematic Odometry Errors in Mobile Robots*. IEEE Transactions on Robotics and Automation, 12(6), 869–880, 1996. 第 III 节说明 UMBmark 实验，第 IV 节给出几何推导和校正公式，第 V 节列出实验结果。[英文原版](01_Odometry_Calibration_1996.pdf) · [中英双语版](双语译文/01_Odometry_Calibration_1996.zh.dual.pdf) · [DOI](https://doi.org/10.1109/70.544770)
