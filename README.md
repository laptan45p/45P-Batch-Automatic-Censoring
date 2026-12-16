# 45P Batch Automatic Censoring — ヴェール

イラスト・実写の対象を検出して、ローカルでモザイク処理するツールです。
最新版のオフライン版は **`veil_offline` フォルダ**にあります。

## Windowsで使う

1. [Releases](https://github.com/laptan45p/45P-Batch-Automatic-Censoring/releases/latest) の **`veil-offline.zip`** をダウンロードして解凍します（検出モデル2つを同梱）。
2. 解凍した `veil-offline/run.bat` を実行します。Python 3.10以上が必要です。
3. 初回のみフォルダ内の `.venv` にライブラリを導入します。画像処理はこのPC内で行います。

ソースから使う場合は、GitHubの **Code → Download ZIP** またはgit cloneで取得し、`veil_offline/run.bat` を実行してください。

検出モデル2つは `veil_offline/models` に含まれています。起動用ファイルと同じフォルダ構成を維持してください。

## v1.2.0 の新機能

- 検出モードを追加。初期値の「高速」は画像全体を1回、「高精度」は全体と重なりのある4分割を計5回、「最高精度」は全体と9分割を左右反転した画像でも調べて計20回検出します。周辺の再検出は別途行います。
- 高速・高精度でも「左右反転も検出する」を選べます。反転した位置を元に戻し、同じ部位の重なる候補をまとめます。
- 「部位別の信頼度」で0を選ぶと共通値を使います。0.15〜0.70を選ぶとその部位だけ設定を上書きします。
- 「要確認一覧」に、選択した部位の信頼度12%以上かつ設定値未満の候補を黄色い枠で表示します。候補は自動処理されません。画像を選ぶと手動修正欄で開けます。確実に指定範囲を処理したい場合は「範囲全体にかける」を選んで保存してください。
- 黄色い枠は保存されません。一覧は自動処理時の記録で、手動修正後も残ります。候補がない画像でも見逃しはあり得ます。

分割や反転を増やすと処理時間が延び、誤検出が増える場合があります。実画像での検出率や誤検出率の変化は未測定です。

## その他の機能

- PNG／JPEGの保存形式選択（ZIP・指定フォルダ・手動修正の保存に反映）
- 輪郭に沿うモザイク：簡易方式（GrabCut）／初代SAM／SAM 2.1を選択
- 輪郭の余白調整、検出済み周辺の拡大再検出
- Canvasで検出漏れを囲んで再検出し、見つかった対象だけを処理
- ペン・消しゴム・戻す・範囲クリア・拡大縮小
- 手動修正結果を比較画像・ZIP・指定した保存先へ反映
- SAM vit_bの自動ダウンロードと、モデル種類に応じた自動読み込み

## SAM 2.1で輪郭を抽出する（任意）

v1.2.0のリリースZIPには含まれていません。main のソースから利用できます。

1. `veil_offline/run.bat` を一度実行してヴェールを閉じます。
2. `veil_offline/install_sam2.bat` で「1 NVIDIA CUDA 12.8」または「2 CPU」を選びます。既存の `.venv` に必要なライブラリを導入します。
3. 1 Tiny、2 Small、3 Base+、4 Large から選びます。公式モデルを `models` にダウンロードし、SHA-256と読み込みを確認します。別のサイズを追加するときも同じBATを使います。
4. `run.bat` で起動し、「輪郭」→「SAM 2.1」で導入したサイズと実行環境を選びます。初期値はSmall／CPUです。

モデルの導入時にはネット接続が必要です。処理はローカルで実行します。一括処理の設定は手動の範囲再検出にも引き継がれます。検出済みの枠から輪郭を推定し、結果が不確かな場合は矩形に戻します。処理結果は比較画面で確認してください。

## 初代SAMモデルの入手先

`veil_offline/install_sam.bat` はSAMライブラリと **vit_b** を導入します（Git・ネット接続が必要）。vit_l・vit_hは手動でダウンロードしてください。

| 画面で選ぶ種類 | 公式モデル | ファイル容量の目安 |
| --- | --- | --- |
| `vit_b` | [sam_vit_b_01ec64.pth](https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth) | 約375MB |
| `vit_l` | [sam_vit_l_0b3195.pth](https://dl.fbaipublicfiles.com/segment_anything/sam_vit_l_0b3195.pth) | 約1.2GB |
| `vit_h` | [sam_vit_h_4b8939.pth](https://dl.fbaipublicfiles.com/segment_anything/sam_vit_h_4b8939.pth) | 約2.4GB |

ファイル名を変えずに **`veil_offline/models`** に入れ、画面で対応する種類を選びます。パス入力は不要です。

詳しい使い方・GPU設定・モデル配置は [オフライン版README](veil_offline/README.md)、変更点と検証範囲は [UPDATE.md](veil_offline/UPDATE.md) を参照してください。

`artifacts/veil-offline.zip` は従来版のアーカイブです。最新版はこのリポジトリの `veil_offline` を使用してください。

## 検証

```bash
python -m unittest discover -s veil_offline -p "test_*.py" -v
```

32項目の自動テストを実施しました。両モデルで単色のテスト画像を使い、Gradioの入力から最高精度モードでのJPEG・ZIP出力まで確認しました。
