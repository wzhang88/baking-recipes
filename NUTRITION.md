# 营养估算 / Nutrition estimates

网站的营养表使用配方文件中的 `nutrition` 字段。`totals` 是原始批量的估算值；网站按材料 Scale 同比例换算整批。只有原记录确认成品数量时才写 `servings`；其他配方由读者自行选择分份数计算每份。切块、熟制失水不会改变整批营养总量，但若实际有损耗、残留或配料品牌不同，结果会变化。

Nutrition totals describe the base batch. Scale multiplies the batch estimates; the per-serving value uses a recorded yield or a visitor-selected division. These are ingredient estimates, not lab measurements.

## 来源与重算

- 基础数据来自 [USDA FoodData Central SR Legacy CSV (April 2018)](https://fdc.nal.usda.gov/download-datasets/)，每种食材的 FDC ID 存入对应 JSON 的 `nutrition.sources`。`scripts/recalculate_nutrition.py` 列出每个已估算配方的原料克数与代入方式。
- 标准一盒 Philadelphia 原味砖装奶油奶酪按 [8 oz / 约 226 g 产品标签](https://www.kraftheinz.com/philadelphia/products/00021000612239-original-cream-cheese)；巴斯克用这一换算。轻芝士手写记录有 `250g` 旁注，仍待核算。
- 下载官方 CSV 压缩包后，运行 `python3 scripts/recalculate_nutrition.py /path/to/FoodData_Central_sr_legacy_food_csv_2018-04.zip`，再审查 JSON diff。数据压缩包不提交仓库。
- `addedSugar` 只在明确计量了外加砂糖的配方中填写。果酱、炼乳、含糖酱和混合配料的糖含量不一定能分出“添加糖”，此时留空。某些食材缺营养项时，整项省略，不以 0 代替。

## 适用范围

目前 29 份配方中，紫薯冰面包及另 12 份有估算，其中部分明确只覆盖面皮、蛋挞液、派馅或甜味基础面团；其余 16 份用 `nutrition.pending` 说明缺少的品牌标签、实际用量、版本或产量。未记录切块数的整批估算不默认推测份数。每张表下的中英文备注写明代入与未计入材料；按配方查阅，不应把部分用量当成整道成品。

To add a recipe, first fix the actually used ingredient quantities and any branded nutrition labels. Add `totals`, bilingual `note`, and `sources`; include `servings` only when the recorded yield is known. Otherwise add bilingual `pending`. Review the partial scope (`scope`) and ensure any unmeasured salt does not produce a misleading sodium total.
