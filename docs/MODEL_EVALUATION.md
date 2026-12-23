# StyleSync Model V1 evaluation

**Final benchmark on 1,506 held-out Myntra catalogue images.** The model picked the correct category first for **1,341 images (89.04% top-1 accuracy)**. It included the correct category somewhere in its first three suggestions for **1,494 images (99.20% top-3 accuracy)**.

For 153 images, a person would need to choose the second or third suggestion. For another 12, the correct answer was outside the shortlist. A garment confirmation screen should allow users to choose any category. The benchmark measures the model's suggestions, not the choices a user will make.

## Model and training

Model V1 is the unchanged epoch 8 checkpoint at `ml/models/classifier_head.pt`. It contains a learned final layer and metadata. Reconstructing the model also requires the matching MobileNetV3 Small ImageNet-1K V1 weights. The [development log](DEVELOPMENT_LOG.md) records the checkpoint checksum, training history and confusion matrices.

- **Input.** Convert to RGB and apply the pretrained torchvision resize, 224 × 224 centre crop and normalisation. There was no random image augmentation.
- **Transfer learning.** The pretrained layers extract 1,024 features per image. They stayed frozen, so training reused cached features. Dropout was active during training. Only the final linear layer learned, with one output for each of nine categories.
- **Training.** The [training script](../ml/train_classifier.py) used seed 42, Adam at 0.001, cross-entropy loss, batches of eight and ten epochs. The highest validation macro F1 selected epoch 8, giving each category equal influence. Training loss at that epoch was 0.235206. Historical training accuracy was never measured.

## Dataset and split design

The Myntra subset contains 15,058 labelled catalogue entries. Day 2 grouped identical image files by SHA-256 before splitting with seed 42. This kept byte-identical copies in the same split. Different files may still show very similar garments. The split preserved approximately 80% of each category for training, 10% for validation and 10% for testing.

| Category | Train | Validation | Test | Total |
|---|---:|---:|---:|---:|
| T-shirts | 5,145 | 643 | 643 | 6,431 |
| Shirts | 2,508 | 314 | 314 | 3,136 |
| Kurtas | 1,471 | 184 | 184 | 1,839 |
| Tops | 1,227 | 153 | 153 | 1,533 |
| Jeans | 452 | 56 | 56 | 564 |
| Shorts | 364 | 46 | 46 | 456 |
| Dresses | 312 | 39 | 39 | 390 |
| Sarees | 341 | 43 | 43 | 427 |
| Sweatshirts | 226 | 28 | 28 | 282 |
| **Total** | **12,046** | **1,506** | **1,506** | **15,058** |

## Official Myntra benchmark

The [evaluator](../ml/evaluate_classifier.py) checked the epoch, class IDs and pretrained weights. It ran the complete model on CUDA in batches of 64 with dropout and gradient tracking disabled. It used the same preprocessing as validation during training. The reconstructed model reproduced the checkpoint's validation accuracy, macro F1 and all 81 confusion matrix counts.

The recorded environment used Python 3.12.10, PyTorch 2.11.0+cu128, torchvision 0.26.0+cu128 and Pillow 13.0.0. With the local split manifest, photos, checkpoint and cached weights present, `ml/evaluate_classifier.py` defaults to validation. The original held-out run required both `--split test` and `--confirm-test`. The evaluator now stops before opening the split if the final test report already exists. Use the saved results for V1 comparisons.

After explicit approval, a single confirmed test run evaluated the fixed model on all held-out images. No test results guided checkpoint selection or tuning. The following tables use those saved results.

| Metric | Validation | Final test |
|---|---:|---:|
| Top-1 accuracy | 90.70% | 89.04% |
| Top-3 accuracy | 98.87% | 99.20% |
| Macro F1 | 87.96% | 84.37% |
| Weighted F1 | 90.82% | 89.30% |
| Mean cross-entropy loss | 0.280247 | 0.323496 |

Test accuracy fell by 1.66 percentage points and macro F1 by 3.59 points. Macro F1 averages all nine class scores equally. Weighted F1 gives more influence to classes with more images, such as T-shirts. Cross-entropy penalises confident mistakes heavily. Lower loss is better.

## Where predictions succeed and fail

Precision measures how often a prediction of a category was correct. Recall measures how many actual examples of that category were found. F1 balances both.

| Test category | Correct / actual | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| T-shirts | 596 / 643 | 95.21% | 92.69% | 93.93% |
| Shirts | 288 / 314 | 95.05% | 91.72% | 93.35% |
| Kurtas | 160 / 184 | 86.02% | 86.96% | 86.49% |
| Tops | 112 / 153 | 65.50% | 73.20% | 69.14% |
| Jeans | 54 / 56 | 100.00% | 96.43% | 98.18% |
| Shorts | 46 / 46 | 93.88% | 100.00% | 96.84% |
| Dresses | 26 / 39 | 52.00% | 66.67% | 58.43% |
| Sarees | 42 / 43 | 100.00% | 97.67% | 98.82% |
| Sweatshirts | 17 / 28 | 68.00% | 60.71% | 64.15% |

Sarees and jeans had the highest F1. Dresses had the lowest. Only 26 of 50 dress predictions were correct. Of the 24 incorrect dress predictions, 12 were kurtas. Sweatshirt recall was lowest, with 11 of 28 missed. With so few examples, one additional correct prediction changes recall by 3.57 percentage points.

The largest source of errors was confusion between T-shirts and tops. The classifier called 36 T-shirts tops and 17 tops T-shirts. Together those account for 53 of 165 mistakes.

## Limits and future work

The benchmark covers nine catalogue labels. It cannot establish performance on user photos or shopping screenshots. The manifest does not separate standalone garments from garments worn by models. A centre crop may cut off important details or retain several garments, interface elements or background objects. One earlier screenshot prediction cannot estimate accuracy across those conditions.

Future evaluations could expand the home sample and separately measure model-worn items and screenshots. Record counts and errors for each source, including ambiguous examples. Keep private images local. For future versions, review ambiguous training labels, collect more examples of underrepresented categories and compare cropping or augmentation strategies on validation data. Keep V1 fixed and reserve fresh independent examples for future benchmarks.

## Reproduce the six charts locally

From the project root, use the existing Python virtual environment with Pillow. The [chart script](../ml/visualize_evaluation.py) reads the Day 3 history table in this repository's development log, the local split manifest at `data/myntra/manifest_with_splits.csv` and the saved `val_metrics.json` and `test_metrics.json` in `ml/results/`. The manifest and JSON reports are ignored by Git and must already be present. The script does not load the model or open dataset photos.

```powershell
.\.venv\Scripts\python.exe ml/visualize_evaluation.py
```

The following local PNGs are also ignored by Git.

| File under `ml/results/` | What to read |
|---|---|
| `loss_curves.png` | Training and validation cross-entropy over ten epochs |
| `validation_curves.png` | Validation accuracy and macro F1 with epoch 8 marked |
| `test_confusion_matrix.png` | Actual rows and predicted columns. Numbers are counts, colour is the percentage of the row. |
| `class_performance.png` | Precision, recall and F1 by test category |
| `dataset_distribution.png` | Class totals and counts for each split |
| `validation_vs_test.png` | Four percentage metrics and loss in its own units |

## Separate exploratory sample

### First home photo results

The owner confirmed four fresh standalone garments photographed in natural light. Only three had supported labels. Top-1 and top-3 accuracy were both **1/3 (33.33%)**. The model correctly identified the T-shirt but omitted jeans from both shortlists. Two categories in one setting cannot establish general home-photo accuracy. The final Myntra benchmark remains separate at 89.04% top-1 and 99.20% top-3.

| Target | First | Second | Third |
|---|---|---|---|
| Pink T-shirt | T-shirts 88.14% | Tops 6.40% | Shirts 5.41% |
| Black denim jeans | Shorts 62.62% | Dresses 33.47% | Sarees 1.86% |
| Light blue jeans | Dresses 55.79% | Shirts 25.05% | Shorts 9.29% |
| Grey joggers (excluded) | Dresses 32.56% | Sarees 25.11% | Shirts 16.69% |

The 1,200 × 1,600 photos were resized to about 256 × 341 and centre-cropped to 224 × 224. This kept roughly 66% of the original height, cutting off the hems of both jeans. Missing length cues and differences from catalogue photography may have contributed. This run cannot isolate the cause. Users need a way to select a category outside the three suggestions.

The joggers were assessed separately. V1 must distribute its scores among nine known labels and cannot select joggers or report an unknown class. A manual entry option is important for unsupported clothing. The four photos count as previously seen for future evaluations.

### Preparing another sample

Use [the local sample evaluator](../ml/evaluate_real_world.py) only after labelling the images. This small convenience sample is exploratory and **not statistically representative**. Keep its results separate from the final Myntra benchmark.

Place local JPEG or PNG photos under `data/real_world/photos/`. Create or fill in `data/real_world/labels.csv` using this format. The rows below are examples only.

```csv
image_path,label,image_type,status
photos/01.jpg,Kurtas,standalone,fresh
photos/02.png,Jeans,model_worn,fresh
photos/03.png,Dresses,screenshot,seen
```

- Use one target garment per row. Decide the correct category before looking at predictions. Allowed labels are `Tshirts`, `Shirts`, `Kurtas`, `Tops`, `Jeans`, `Shorts`, `Dresses`, `Sarees` and `Sweatshirts`.
- Use a descriptive image type consistently. The script accepts any non-empty type. Relative paths start at the CSV folder. Absolute local paths outside the repository also work. Quote paths containing commas.
- Mark previously tried images, including crops of those images, as `seen`. Reserve `fresh` for genuinely new examples. Status is supplied manually. Identical file copies within one CSV are rejected, but the script cannot detect a prior run or a re-encoded image. Keep the original labels with the report and mark reused examples as seen in subsequent samples.
- Once ready, run `.\.venv\Scripts\python.exe ml/evaluate_real_world.py` from the project root. An optional positional argument selects a different local CSV. The latest report replaces `ml/results/real_world.json`. Preserve any earlier reports separately under the ignored results folder if needed.

Read the fresh group first. The combined score includes seen examples and is descriptive only. The report uses CSV row numbers starting at 2, lists three softmax scores per image and flags top-1 and top-3 misses. Multiply scores by 100 for percentages. They are model scores, not calibrated probabilities of correctness. A group with no examples has null accuracy. Git ignores both input and output folders. Keep private files in these locations or outside the repository.

## Exploratory comparison of centre cropping and padding

All four home photos had already been seen. This comparison checks a hypothesis prompted by their earlier errors and is **not an independent benchmark**. Model V1 stayed in evaluation mode on CUDA. Both inputs used RGB, bilinear resizing, the same per-channel normalisation and the unchanged epoch 8 weights.

- A used the original 256-pixel short edge followed by a 224 × 224 centre crop.
- B resized the entire frame to 168 × 224 and added 28 pixels on each side at the normalisation mean (zero after normalisation).

| Supported photos only | Top-1 | Top-3 |
|---|---:|---:|
| A · Original crop | 1/3 (33.33%) | 1/3 (33.33%) |
| B · Full frame with padding | 1/3 (33.33%) | 2/3 (66.67%) |

Only the T-shirt ranked first correctly under either method. The padded light blue jeans reached third place at 7.33%, while the first choice remained dresses. Black jeans stayed outside the top three. Unsupported joggers were excluded and ranked as dresses both times. The input previews show both jeans' hems restored by padding. B also reduces the size of the garment and shows more background, so this comparison cannot isolate the effect of garment length. The single extra shortlist hit does not justify changing V1. The official Myntra scores remain separate and unchanged.

### Reproducing the comparison privately

The [comparison script](../ml/compare_preprocessing.py) uses the same V1 loader and cached weights as the evaluator. An exact replay requires the original private images and their separate local `data/real_world/comparison.csv`. For a different set, use the four-column CSV format above, mark every row `seen`, and use the literal label `unsupported` for any item outside the nine classes. Include at least one supported item. Only the comparison tool accepts this exclusion label. Keep the first-run CSV unchanged.

For a future authorised replay from the project root, the command is

```powershell
.\.venv\Scripts\python.exe ml/compare_preprocessing.py data/real_world/comparison.csv
```

The script uses each image twice with a single frozen model. It fits the longer edge to 224 pixels for B, centres the result and pads the remaining space. It saves row-labelled previews and per-image scores to `ml/results/preprocessing/replay/inputs.png` and `comparison.json` in the same directory. A new replay replaces those two files. The original comparison is preserved one directory above. To verify a replay, compare the labels, scores and supported hit counts by CSV row. The preview is private because it contains the actual model inputs. Git excludes images, manifests and results. A fresh checkout alone cannot reproduce private images or recreate their scores.

## Day 5 integration requirements

Keep Model V1 at epoch 8 with the original resize and centre crop. Padding remains experimental.

1. **Require explicit confirmation before saving.** Show the suggested category and editable garment details. Even a high score must never trigger automatic saving. Save the user's confirmed values and allow cancellation without creating a garment.
2. **Always allow manual category selection.** Show up to three suggestions when available and let the user choose any supported category. Keep manual entry available without an image and when inference fails.
3. **Handle unsupported clothing.** Offer an Other option with a user-entered category, such as joggers. Preserve that description without forcing a match to one of the nine labels. Scores cannot reliably detect an unsupported item. Do not treat a model guess as a confirmed category.

Verify these flows with a correct suggestion, a category absent from the shortlist, an unsupported item and a manual entry without a photo.
