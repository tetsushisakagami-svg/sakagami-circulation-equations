# 1L地球圏 補項式・特殊ブリッジパッケージ

Verification Laboratory v4.100 の仮説ブリッジです。実装は `earth_1l_special_bridge.py`（`PACKAGE_VERSION = "2.900"`）です。

確立された 1L 地球圏の参照式と、阪上循環方程式群の定数（`c_bias`、`kappa = 1/6`、`PHYSICAL_FLOOR`）を、明示的な補項式 `Δ_Sakagami` で接続します。標準式は各開領域での参照のまま残します。本パッケージは特殊相対論・一般相対論・熱力学・量子論・電磁気学を反証・置換しません。

## 位置づけ

- 全エントリのラベルは `仮説` / `HYPOTHESIS` です。
- `verification_status` は `HYPOTHESIS_BRIDGE`、`physical_validity` は `NOT_VERIFIED` です。
- `standard_1l_limit_verified` は評価時に計算します。カタログへ合格をハードコードしません。
- `λ = 0` のとき、開領域の既定入力で架橋式は標準 1L 式へ機械精度で戻ります。
- `λ > 0` のとき、境界入力は有限値になるよう循環定数でガードします。有限値は物理的妥当性の証明ではありません。
- 観測・推論・仮説・比喩を区別します。
- 過去記録 `0.81649658`（`RESOLVED_INPUT_ERROR`）は保持します。
- `c_bias = 1/(6*sqrt(3))` は第8式を 1 にするための正規化であり、幾何学的由来は未確認です。

## ブリッジ一覧

| ID | 族 | 標準 1L 式 | 境界・領域ギャップ |
|:---|:---|:---|:---|
| `sr_lorentz_gamma` | 特殊相対論 | `γ(v)=1/√(1-v²/c²)` | `v→c` で γ が発散する計算境界 |
| `sr_energy_momentum` | 特殊相対論 | `E=√((pc)²+(mc²)²)` | 分散残差と零運動量・零質量の角 |
| `sr_proper_time` | 特殊相対論 | `dτ=dt/γ(v)` | `v→c` の時計評価 |
| `sr_velocity_addition` | 特殊相対論 | `u⊕v=(u+v)/(1+uv/c²)` | `|u|=|v|=c` 近傍と `u=c, v=-c` の 0/0 チャート |
| `sr_doppler` | 特殊相対論 | `√((1-β)/(1+β))` | `β→±1` |
| `gr_schwarzschild_horizon` | 一般相対論 | `z=1/√(1-r_s/r)-1`、弱場 `Φ=-GM/r` | `r→r_s⁺` と `r→0` |
| `thermo_entropy_dissipation` | 熱力学 | `dS=δQ_rev/T` | `T→0` と二熱源のエントロピー生成診断 |
| `quantum_heisenberg` | 量子 | `Δp_min=(ħ/2)/Δx` | `Δx→0` |
| `em_maxwell_lorentz` | 電磁気 | `E=k_e Q/r²`、`F=q(E+vB)` | `r→0` のクーロン評価 |

各エントリは標準評価器、補項式、架橋評価器、逆写像による可逆性残差、限界注記を持ちます。

## 実行

```bash
python3 earth_1l_special_bridge.py --summary
python3 earth_1l_special_bridge.py --verify
python3 earth_1l_special_bridge.py --json
python3 earth_1l_special_bridge.py --bridge sr_lorentz_gamma --json
python3 earth_1l_special_bridge.py --catalog
```

`--json` 出力は Valcuria / Kindrithia などの機械可読パイプライン向けです。検査件数や有限値は、数学的証明・物理的妥当性・独立再現・査読の指標ではありません。
