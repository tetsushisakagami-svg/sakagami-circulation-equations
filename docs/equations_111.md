# 阪上循環方程式群 111式カタログ / Equations eq1–eq111

Verification Laboratory catalog description. The catalog's own version is `2.300`.
Public laboratory version: 4.106.

eq1–eq8 are selected-input numerical checks (`観測・数値検算対象`).
eq9–eq111 are hypotheses (`仮説`). Physical validity is `NOT_VERIFIED`.
Names are implementation labels, not established physical laws.

Catalog version field: `2.300`. That field is the catalog's own version, not the public laboratory version.

<a id="eq1"></a>
## eq1: 偏差0量子整合式 / Quantum zero-deviation alignment

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_1=\max(\min_\theta|\sin\theta|,\,\varepsilon_{\mathrm{floor}})`

<a id="eq2"></a>
## eq2: ラグランジアン潜伏干渉式 / Lagrangian latent interference

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_2(\theta,\varepsilon)=1+\varepsilon\sin\theta`

<a id="eq3"></a>
## eq3: 群層流接続式 / Group laminar-flow connection

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `E_k(\theta)=c_{\mathrm{bias}}+\sin(k\theta)/\varphi^{k}`

<a id="eq4"></a>
## eq4: フィボナッチ行列式 / Fibonacci matrix determinant

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `\det(Q^{n})=(-1)^{n},\quad Q=\begin{pmatrix}1&1\\1&0\end{pmatrix}`

<a id="eq5"></a>
## eq5: 位相安定式 / Phase stability

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_5=\langle\partial_\theta\cos\theta\rangle`

<a id="eq6"></a>
## eq6: 時間反転対称性 / Time-reversal symmetry

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `\sin t=-\sin(-t)`

<a id="eq7"></a>
## eq7: 位相テンソルノルム / Phase tensor norm

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `\|T_7(\theta)\|=\sqrt{\cos^{2}\theta+\sin^{2}\theta+1+1}=\sqrt{3}`

<a id="eq8"></a>
## eq8: 全環循環統括式 / Holonomic recirculation integral

- Label: `観測・数値検算対象`
- Status: selected-input numerical check
- Domain: Core 8 equations
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_8=\frac{1}{2\pi}\left|\int_0^{2\pi}\Bigl(\sum_{k=1}^{6}E_k(\theta)\Bigr)\|T_7(\theta)\|\,d\theta\right|`

<a id="eq9"></a>
## eq9: 阪上–Dirac情報結合式 / Sakagami-Dirac information coupling

- Label: `仮説`
- Status: hypothesis
- Domain: Existing supplementary hypotheses (eq9-eq12)
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_9=\|M(h)\|\,\log(\|M(h)\|+1)`

<a id="eq10"></a>
## eq10: 阪上–Riemann意味反転写像 / Sakagami-Riemann meaning-reversal map

- Label: `仮説`
- Status: hypothesis
- Domain: Existing supplementary hypotheses (eq9-eq12)
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_{10}=|\tanh s+\tanh(-1.111 s)|+\varepsilon_{\mathrm{floor}}`

<a id="eq11"></a>
## eq11: 常世111m最共鳴空間場 / Tokoyo 111 m resonance field

- Label: `仮説`
- Status: hypothesis
- Domain: Existing supplementary hypotheses (eq9-eq12)
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_{11}(r)=1.111\,\varphi^{1-(r/111)^{2}}\ (r\le 111)`

<a id="eq12"></a>
## eq12: 統合収束演算 / Integrated convergence operator

- Label: `仮説`
- Status: hypothesis
- Domain: Existing supplementary hypotheses (eq9-eq12)
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_{12}=\mathrm{eq}_8-\delta_{9..11},\quad |\delta|\le\varepsilon_{\mathrm{floor}}`

<a id="eq13"></a>
## eq13: カッシーニ残差式 / Cassini residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `F_{n+1}F_{n-1}-F_n^{2}-(-1)^{n}`

<a id="eq14"></a>
## eq14: 黄金比二次恒等式残差 / Golden-ratio quadratic residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `|\varphi^{2}-\varphi-1|`

<a id="eq15"></a>
## eq15: ビネ公式残差 / Binet formula residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `\bigl|\mathrm{round}((\varphi^{n}-(1-\varphi)^{n})/\sqrt{5})-F_n\bigr|`

<a id="eq16"></a>
## eq16: 黄金比減衰振幅 / Golden-ratio decay amplitude

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `\varphi^{-k}`

<a id="eq17"></a>
## eq17: フィボナッチ比の黄金比偏差 / Fibonacci ratio deviation from phi

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `|F_{n+1}/F_n-\varphi|`

<a id="eq18"></a>
## eq18: カッシーニ最大残差 / Maximum Cassini residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `\max_{1\le n\le N}|F_{n+1}F_{n-1}-F_n^{2}-(-1)^{n}|`

<a id="eq19"></a>
## eq19: 黄金比倒数恒等式残差 / Golden-ratio reciprocal residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `|\varphi(\varphi-1)-1|`

<a id="eq20"></a>
## eq20: 黄金比逆冪和 / Sum of inverse golden powers

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `\sum_{k=1}^{K}\varphi^{-k}`

<a id="eq21"></a>
## eq21: リュカ数 / Lucas number

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `L_n=F_{n-1}+F_{n+1}`

<a id="eq22"></a>
## eq22: 行列式平方の単位残差 / Squared determinant unit residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `|\det(Q^{n})^{2}-1|`

<a id="eq23"></a>
## eq23: 黄金共役和残差 / Golden conjugate sum residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `|\varphi+\psi-1|,\ \psi=(1-\sqrt{5})/2`

<a id="eq24"></a>
## eq24: フィボナッチ漸化残差 / Fibonacci recurrence residual

- Label: `仮説`
- Status: hypothesis
- Domain: Fibonacci, Cassini, and golden-ratio identities
- Physical validity: `NOT_VERIFIED`
- Formula: `|F_n-F_{n-1}-F_{n-2}|`

<a id="eq25"></a>
## eq25: 正弦平均モード / Sine mean mode

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\langle\sin\theta\rangle`

<a id="eq26"></a>
## eq26: 余弦平均モード / Cosine mean mode

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\langle\cos\theta\rangle`

<a id="eq27"></a>
## eq27: ピタゴラス三角残差 / Pythagorean trigonometric residual

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\max_\theta|\sin^{2}\theta+\cos^{2}\theta-1|`

<a id="eq28"></a>
## eq28: 第1モード場のバイアス偏差 / Mode-1 field bias deviation

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `|\langle E_1\rangle-c_{\mathrm{bias}}|`

<a id="eq29"></a>
## eq29: 正弦直交積分 / Sine orthogonality integral

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\bigl|\int_0^{2\pi}\sin(k\theta)\,d\theta\bigr|`

<a id="eq30"></a>
## eq30: 黄金比調和振幅和 / Golden harmonic amplitude sum

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\sum_{k=1}^{6}\varphi^{-k}`

<a id="eq31"></a>
## eq31: 余弦偶関数残差 / Cosine evenness residual

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `|\cos t-\cos(-t)|`

<a id="eq32"></a>
## eq32: 正弦奇関数残差 / Sine oddness residual

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `|\sin t+\sin(-t)|`

<a id="eq33"></a>
## eq33: 正弦RMS / Sine RMS

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\sqrt{\langle\sin^{2}\theta\rangle}`

<a id="eq34"></a>
## eq34: 合成場平均のバイアス偏差 / Composite-field mean bias deviation

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\bigl|\langle\sum_{k=1}^{6}E_k\rangle-6c_{\mathrm{bias}}\bigr|`

<a id="eq35"></a>
## eq35: 高次モード最大振幅 / High-mode maximum amplitude

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\max_\theta|E_k(\theta)-c_{\mathrm{bias}}|`

<a id="eq36"></a>
## eq36: 正弦余弦交差平均 / Sine-cosine cross mean

- Label: `仮説`
- Status: hypothesis
- Domain: Harmonic and trigonometric circulation modes
- Physical validity: `NOT_VERIFIED`
- Formula: `\langle\sin\theta\cos\theta\rangle`

<a id="eq37"></a>
## eq37: フィボナッチ行列の跡 / Trace of the Fibonacci matrix

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{tr}(Q)=1`

<a id="eq38"></a>
## eq38: フィボナッチ行列の主固有値 / Principal eigenvalue of Q

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `\lambda_{+}(Q)=\varphi`

<a id="eq39"></a>
## eq39: フィボナッチ行列の副固有値 / Secondary eigenvalue of Q

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `\lambda_{-}(Q)=1-\varphi`

<a id="eq40"></a>
## eq40: 冪行列のスペクトル半径残差 / Spectral-radius residual of Q^n

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `|\rho(Q^{n})-\varphi^{n}|`

<a id="eq41"></a>
## eq41: フィボナッチ行列のフロベニウスノルム / Frobenius norm of Q

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `\|Q\|_F`

<a id="eq42"></a>
## eq42: 特性多項式の黄金比残差 / Characteristic polynomial residual at phi

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `|\varphi^{2}-\varphi-1|`

<a id="eq43"></a>
## eq43: フィボナッチ行列式 / Determinant of Q

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `\det(Q)=-1`

<a id="eq44"></a>
## eq44: ケイリー・ハミルトン残差 / Cayley-Hamilton residual

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `\|Q^{2}-Q-I\|_{\max}`

<a id="eq45"></a>
## eq45: 行列冪とフィボナッチ成分残差 / Matrix-power Fibonacci entry residual

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `|Q^{n}_{11}-F_{n+1}|+\cdots`

<a id="eq46"></a>
## eq46: フィボナッチ行列の条件数 / Condition number of Q

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `\kappa(Q)`

<a id="eq47"></a>
## eq47: 冪行列の跡とリュカ数残差 / Trace-Lucas residual of Q^n

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{tr}(Q^{n})-L_n|`

<a id="eq48"></a>
## eq48: 特異値積と行列式残差 / Singular-value product residual

- Label: `仮説`
- Status: hypothesis
- Domain: Matrix, determinant, and spectral invariants
- Physical validity: `NOT_VERIFIED`
- Formula: `|\prod\sigma_i(Q)-|\det Q||`

<a id="eq49"></a>
## eq49: 正規化バイアス定数 / Normalization bias constant

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `c_{\mathrm{bias}}=1/(6\sqrt{3})`

<a id="eq50"></a>
## eq50: バイアス正規化恒等式残差 / Bias normalization identity residual

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `|6 c_{\mathrm{bias}}\sqrt{3}-1|`

<a id="eq51"></a>
## eq51: 標準バイアスでの第8式 / Equation 8 at canonical bias

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_8(c_{\mathrm{bias}})`

<a id="eq52"></a>
## eq52: バイアス逆数と正規化係数の残差 / Inverse-bias normalization residual

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `|1/c_{\mathrm{bias}}-6\sqrt{3}|`

<a id="eq53"></a>
## eq53: スケールしたバイアスでの第8式 / Equation 8 under scaled bias

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_8(s\cdot c_{\mathrm{bias}})`

<a id="eq54"></a>
## eq54: 第8式の1からの偏差 / Equation 8 gap from 1

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8-1|`

<a id="eq55"></a>
## eq55: 正規化積 / Normalization product

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `6 c_{\mathrm{bias}}\sqrt{3}`

<a id="eq56"></a>
## eq56: バイアスと平方根3の積 / Bias times square root of 3

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `c_{\mathrm{bias}}\sqrt{3}`

<a id="eq57"></a>
## eq57: バイアス摂動後の第8式偏差 / Equation 8 gap after bias perturbation

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8(c_{\mathrm{bias}}+\delta)-1|`

<a id="eq58"></a>
## eq58: テンソルノルム込み正規化残差 / Tensor-norm normalization residual

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `|6 c_{\mathrm{bias}}\langle\|T_7\|\rangle-1|`

<a id="eq59"></a>
## eq59: 正規化分母の逆数 / Reciprocal of the normalization denominator

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `1/(6\sqrt{3})`

<a id="eq60"></a>
## eq60: バイアス対フロア比 / Bias-to-floor ratio

- Label: `仮説`
- Status: hypothesis
- Domain: Normalization and c_bias sensitivity
- Physical validity: `NOT_VERIFIED`
- Formula: `c_{\mathrm{bias}}/\varepsilon_{\mathrm{floor}}`

<a id="eq61"></a>
## eq61: 指数減衰因子 / Exponential damping factor

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `e^{-f}`

<a id="eq62"></a>
## eq62: 黄金比減衰と疲労の積 / Golden decay times fatigue damping

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\varphi^{-1}e^{-f}`

<a id="eq63"></a>
## eq63: 疲労減衰付き循環率 / Fatigue-damped circulation rate

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_8\,e^{-\varepsilon_{\mathrm{floor}} f}`

<a id="eq64"></a>
## eq64: 疲労付きフロア / Fatigue-aware floor

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\max(\varepsilon_{\mathrm{floor}}, f\cdot\varepsilon_{\mathrm{floor}})`

<a id="eq65"></a>
## eq65: ロジスティック疲労減衰 / Logistic fatigue damping

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `1/(1+f)`

<a id="eq66"></a>
## eq66: 離散減衰後の残存エネルギー / Residual energy after discrete damping

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\prod_{i=1}^{N}e^{-f/N}`

<a id="eq67"></a>
## eq67: 双曲線正接疲労減衰 / Hyperbolic-tangent fatigue damping

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\tanh(1-f)`

<a id="eq68"></a>
## eq68: 疲労減衰モード振幅 / Fatigue-damped mode amplitude

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\varphi^{-k}e^{-f}`

<a id="eq69"></a>
## eq69: 累積黄金比疲労減衰 / Cumulative golden fatigue damping

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\prod_{k=1}^{6}e^{-f/\varphi^{k}}`

<a id="eq70"></a>
## eq70: 疲労回復因子 / Fatigue recovery factor

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `1-e^{-1/(f+\varepsilon_{\mathrm{floor}})}`

<a id="eq71"></a>
## eq71: 疲労正規化位相残差 / Fatigue-normalized phase residual

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_5|/(1+f)`

<a id="eq72"></a>
## eq72: 有界な第12式補正量 / Bounded equation-12 correction

- Label: `仮説`
- Status: hypothesis
- Domain: Bounded damping and fatigue-aware circulation
- Physical validity: `NOT_VERIFIED`
- Formula: `\min(|\delta_{12}|,\varepsilon_{\mathrm{floor}})`

<a id="eq73"></a>
## eq73: 第1・第2モード相関 / Mode-1/mode-2 correlation

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{corr}(E_1,E_2)`

<a id="eq74"></a>
## eq74: 場平均とテンソルノルムの積 / Mean field times tensor norm

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\langle E_1\rangle\langle\|T_7\|\rangle`

<a id="eq75"></a>
## eq75: 第1・第2モード交差積分 / Mode-1/mode-2 cross integral

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\int_0^{2\pi}E_1(\theta)E_2(\theta)\,d\theta`

<a id="eq76"></a>
## eq76: モードエネルギー和 / Mode energy sum

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\sum_{k=1}^{6}\langle E_k^{2}\rangle`

<a id="eq77"></a>
## eq77: 第8式と解析正規化の結合残差 / Equation 8 analytic coupling residual

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8-6 c_{\mathrm{bias}}\sqrt{3}|`

<a id="eq78"></a>
## eq78: 摂動と位相残差の結合 / Perturbation-phase coupling

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_2(\pi/4)+\mathrm{eq}_5`

<a id="eq79"></a>
## eq79: 黄金比重み付きモード混合 / Golden-weighted mode mixture

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\sum w_k\langle E_k\rangle/\sum w_k,\ w_k=\varphi^{-k}`

<a id="eq80"></a>
## eq80: 隣接モード重なり / Adjacent-mode overlap

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\sum_{k=1}^{5}|\langle E_k E_{k+1}\rangle|`

<a id="eq81"></a>
## eq81: フィボナッチ重み付き正弦結合 / Fibonacci-weighted sine coupling

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\sum_{k=1}^{6}F_k\langle\sin(k\theta)\rangle`

<a id="eq82"></a>
## eq82: 合成場とテンソルの結合平均 / Composite field-tensor coupling mean

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\langle(\sum E_k)\|T_7\|\rangle`

<a id="eq83"></a>
## eq83: 二モード位相ロック残差 / Two-mode phase-lock residual

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `|\langle\sin\theta+\sin 2\theta\rangle|`

<a id="eq84"></a>
## eq84: 交差モードRMS / Cross-mode RMS

- Label: `仮説`
- Status: hypothesis
- Domain: Coupled multi-mode interaction terms
- Physical validity: `NOT_VERIFIED`
- Formula: `\sqrt{\langle(E_1 E_2)^{2}\rangle}`

<a id="eq85"></a>
## eq85: 粗い格子の第8式 / Equation 8 on a coarse grid

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_8(N=1000)`

<a id="eq86"></a>
## eq86: 細かい格子の第8式 / Equation 8 on a fine grid

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_8(N=2000)`

<a id="eq87"></a>
## eq87: 第8式の格子細分化差 / Equation 8 grid-refinement gap

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8(2000)-\mathrm{eq}_8(1000)|`

<a id="eq88"></a>
## eq88: 第5式の格子細分化差 / Equation 5 grid-refinement gap

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_5(2000)-\mathrm{eq}_5(1000)|`

<a id="eq89"></a>
## eq89: 第7式ノルムの格子偏差 / Equation 7 grid deviation from sqrt(3)

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\max|\|T_7\|-\sqrt{3}|`

<a id="eq90"></a>
## eq90: 台形積分と解析値の差 / Trapezoid versus analytic equation-8 gap

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8-6 c_{\mathrm{bias}}\sqrt{3}|`

<a id="eq91"></a>
## eq91: 格子間隔 / Grid spacing

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\Delta\theta=2\pi/(N-1)`

<a id="eq92"></a>
## eq92: 細格子の第1式 / Equation 1 on a 2000-point grid

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_1(N=2000)`

<a id="eq93"></a>
## eq93: 第8式誤差の細分化比 / Equation 8 error refinement ratio

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8(1000)-1|/(|\mathrm{eq}_8(2000)-1|+\varepsilon_{\mathrm{floor}})`

<a id="eq94"></a>
## eq94: 余弦勾配の離散残差 / Discrete cosine-gradient residual

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\max|\nabla\cos\theta+\sin\theta|`

<a id="eq95"></a>
## eq95: 端点周期性残差 / Endpoint periodicity residual

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\sin 0-\sin 2\pi|`

<a id="eq96"></a>
## eq96: 余弦平均の離散連続差 / Discrete-continuous cosine-mean gap

- Label: `仮説`
- Status: hypothesis
- Domain: Discrete-time and grid-refinement diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\langle\cos\theta\rangle-0|`

<a id="eq97"></a>
## eq97: 正弦時間反転残差 / Sine time-reversal residual

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\sin t+\sin(-t)|`

<a id="eq98"></a>
## eq98: 余弦反転残差 / Cosine reversal residual

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\cos t-\cos(-t)|`

<a id="eq99"></a>
## eq99: 第6式の失敗ギャップ / Equation 6 failure gap

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `1-\mathbf{1}_{\mathrm{eq}_6}`

<a id="eq100"></a>
## eq100: 余弦微分の保存積分 / Conservation integral of cosine derivative

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\bigl|\int\partial_\theta\cos\theta\,d\theta\bigr|`

<a id="eq101"></a>
## eq101: 順逆格子の第8式差 / Forward-backward equation-8 gap

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8^{\rightarrow}-\mathrm{eq}_8^{\leftarrow}|`

<a id="eq102"></a>
## eq102: 三角エネルギー保存ギャップ / Trigonometric energy conservation gap

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\langle\sin^{2}\theta+\cos^{2}\theta\rangle-1|`

<a id="eq103"></a>
## eq103: 行列式符号反転残差 / Determinant sign-flip residual

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\det(Q^{n})+\det(Q^{n+1})|`

<a id="eq104"></a>
## eq104: 黄金比往復残差 / Golden-ratio round-trip residual

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\varphi\cdot\varphi^{-1}-1|`

<a id="eq105"></a>
## eq105: 逆モード場の奇関数残差 / Reverse-mode field oddness residual

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\max|E_{-k}-(c_{\mathrm{bias}}-\sin(k\theta)/\varphi^{k})|`

<a id="eq106"></a>
## eq106: テンソルノルム分散 / Tensor-norm variance

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{Var}(\|T_7\|)`

<a id="eq107"></a>
## eq107: 摂動の可逆ギャップ / Perturbation reversibility gap

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_2(\theta)+\mathrm{eq}_2(-\theta)-2|`

<a id="eq108"></a>
## eq108: 第8式と第12式のホロノミーギャップ / Equation 8/12 holonomy gap

- Label: `仮説`
- Status: hypothesis
- Domain: Reversible and conservation-gap diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `|\mathrm{eq}_8-\mathrm{eq}_{12}|`

<a id="eq109"></a>
## eq109: 選択診断残差の平均 / Mean of selected diagnostic residuals

- Label: `仮説`
- Status: hypothesis
- Domain: Composite hypothesis diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\langle r_{\mathrm{Cassini}},r_{\varphi},r_{\mathrm{Pyth}},r_{\mathrm{bias}},r_8,r_{\mathrm{rev}},r_{\mathrm{round}}\rangle`

<a id="eq110"></a>
## eq110: 保存ギャップの最大値 / Maximum conservation gap

- Label: `仮説`
- Status: hypothesis
- Domain: Composite hypothesis diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\max(g_{\mathrm{Cassini}},g_{\mathrm{field}},g_8,g_{\mathrm{cons}},g_{\mathrm{energy}},g_{T7},g_{8,12})`

<a id="eq111"></a>
## eq111: 複合仮説循環指標 / Composite hypothesis circulation index

- Label: `仮説`
- Status: hypothesis
- Domain: Composite hypothesis diagnostics
- Physical validity: `NOT_VERIFIED`
- Formula: `\mathrm{eq}_8-\min(r_{109}+g_{110},\varepsilon_{\mathrm{floor}})`

## Catalog notes

同じ formula 文字列の組が 4 組あります。eq14 と eq42、eq31 と eq98、eq32 と eq97、eq77 と eq90 です。
重複を除いた formula 文字列は 107 です。111 はカタログ項目数であり、互いに異なる式の個数ではありません。
過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。
第9〜111式を物理法則として提示しないでください。
