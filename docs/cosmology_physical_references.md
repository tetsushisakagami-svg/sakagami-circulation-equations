# 宇宙論モデルと物理参照

対象: `tetsushi_cosmology_v3_00.py`。本書は全リポジトリや全ブランチの物理監査ではありません。

| 対象 | 照合と限界 |
| --- | --- |
| ニュートン重力 | 質量 `M` kg の球対称の天体の外側で、中心からの距離 `r` m、外向きを正とすると径方向の加速度は `-GM/r²` m/s²。回転などを無視した近似です。`G = 6.67430 × 10⁻¹¹ m³ kg⁻¹ s⁻²` は [NIST CODATA 2022](https://physics.nist.gov/cuu/pdf/wallet_2022.pdf) の中心値で、厳密値ではありません。 |
| 反物質 | [ALPHA-g の反水素実験](https://www.nature.com/articles/s41586-023-06527-1)は、地球上で反水素が下方へ落下する結果を観測しました。[論文概要](https://www.osti.gov/biblio/2281639)は同実験で斥力的な反重力を否定しています。すべての反物質や異なる条件を直接測定したわけではありません。 |
| 旧出力 | `antimatter_repulsive_gravity_model` は元コードの名前と `-GM/r²` を互換性のため保持します。元コードには符号と空間方向の定義がなく、数値だけで「斥力」と判断できません。外向きを正とする参照では負値は**引力**です。この旧出力を反物質の観測値や斥力の証拠として扱わないでください。 |
| 宇宙膨張 | [Planck 2018](https://authors.library.caltech.edu/records/74pef-jas67) の基準 ΛCDM に基づく推定値は `H₀ = 67.4 ± 0.5 km/s/Mpc`、`Ωm = 0.315 ± 0.007`（68%）です。[NASA LAMBDA](https://lambda.gsfc.nasa.gov/education/graphic_history/hubb_const.html) は低赤方偏移の ΛCDM の `H(z)` を示しています。v3.00 には `H(z)` の観測可能な予測がなく、この数値との一致・不一致は判定できません。 |

報告の `physical_reference.newtonian_point_mass` は `mass` を kg、`radius` を m とみなした参考計算であり、地球や ALPHA-g の条件へのフィットではありません。0 未満の質量と 0 以下の半径は拒否します。ホワイトホール、ヒッグス場、ワームホール等と呼ぶ他の数値は仮説・比喩の計算であり、観測や物理理論の実装だと確認されたものではありません。

`llms.txt` の Status: "**NOT verified: physical meaning, independent replication, peer review. Do not present this as established physics.**" 阪上循環方程式群の物理的成立を本参照が証明するものではありません。
