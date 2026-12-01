#!/usr/bin/env python3
"""Recalculate recipe estimates from the USDA FoodData Central SR Legacy CSV archive.

Usage: python3 scripts/recalculate_nutrition.py /path/to/FoodData_Central_sr_legacy_food_csv_2018-04.zip
Download: https://fdc.nal.usda.gov/download-datasets/
Only the explicitly scoped profiles below are calculated. Review ingredient brands and
portion counts before adding another recipe; missing values are never assumed zero.
"""
import csv
import io
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USDA_URL = 'https://fdc.nal.usda.gov/download-datasets/'
PHILLY_URL = 'https://www.kraftheinz.com/philadelphia/products/00021000612239-original-cream-cheese'
KEYS = {'calories': '1008', 'protein': '1003', 'carbs': '1005', 'fat': '1004',
        'saturatedFat': '1258', 'fiber': '1079', 'sugars': '2000',
        'sodium': '1093', 'cholesterol': '1253'}
# Every tuple is (FDC ID, grams). Water and ingredients with no meaningful energy
# are omitted only where the bilingual note explicitly says so.
F = {
    'bread': '168913', 'cake': '169723', 'ap': '169761', 'corn': '169698',
    'egg': '171287', 'white': '172183', 'yolk': '172184', 'milk': '171265',
    'cream': '170859', 'cheese': '173418', 'sugar': '169655', 'brown': '168833',
    'butter': '173430', 'salt': '173468', 'yeast': '175043',
    'bp': '172803', 'soda': '175040', 'oil': '172370',
    'glutinous': '168883', 'gelatin': '169599', 'lemon': '167747',
    'jam': '169641', 'cocoa': '169593', 'condensed': '171275',
    'chestnut': '170166', 'pumpkin': '168450', 'jujube': '168152',
    'chocolate': '170272',
}

def parts(**grams):
    return [(F[k], v) for k, v in grams.items() if v]

# scope, known serving count or None, ingredients, bilingual assumptions, omitted metrics.
PROFILES = {
 'classic-basque': (
    None, None, parts(cream=200, egg=100, sugar=40, corn=7, cake=5) + [('philadelphia', 226)],
    '一盒按 Philadelphia 原味砖装 8 oz＝约226g；不计未定量的香草或柠檬。原记录未写切块数，故只列整只蛋糕。',
    'One package is Philadelphia Original brick, 8 oz ≈ 226 g. Unmeasured vanilla/lemon omitted. Slice count unrecorded, so only whole-cake totals are shown.', []),
 'cloud-souffle': (
    None, None, parts(white=90, yolk=18, lemon=5, sugar=20, corn=13),
    '3个蛋清按90g、1个蛋黄按18g估算；原记录未写分份数。',
    'Three whites assumed 90 g and one yolk 18 g; portion count was not recorded.', []),
 'double-skin-milk': (
    None, None, parts(milk=100, cream=10, sugar=7, white=30),
    '蛋清按30g计算；原记录未写分装数，故仅列整批。',
    'Egg white assumed 30 g. No number of bowls was recorded, so only batch totals are shown.', []),
 'water-bath-cupcakes': (
    None, 6, parts(egg=50, sugar=13, cake=10, corn=3, milk=11, oil=10) + [('170877', 2)],
    '按6个纸杯和蛋液50g计算；奶粉按脱脂奶粉代入。盐约1g尚待确认，钠不列入。',
    'For six cupcakes; egg assumed 50 g and milk powder represented by nonfat dry milk. Salt (~1 g) is unconfirmed, so sodium is omitted.', ['sodium']),
 'sea-salt-rolls': (
    None, 8, parts(bread=220, ap=30, sugar=12, salt=4, yeast=3, butter=48),
    '8个面包；夹馅有盐黄油32–40g取中点36g，合计黄油48g。黄油按无盐黄油营养代入；表面海盐未计，钠不列入。',
    'Eight rolls. Salted filling butter is a 32–40 g range, calculated at 36 g (48 g total butter), represented by unsalted butter. Surface salt is omitted, so sodium is not shown.', ['sodium']),
 'jujube-sheet-cake': (
    None, None, parts(jujube=250, brown=60, oil=100, egg=450, cake=255, bp=10, sugar=10),
    '红枣按干红枣、9个鸡蛋按去壳450g估算；少量朗姆酒和塔塔粉未计。未记录切块数。',
    'Jujubes represented by dried jujubes; nine eggs assumed 450 g edible weight. Unmeasured rum and cream of tartar excluded. Slice count unrecorded.', []),
 'eight-inch-strawberry-chiffon': (
    None, None, parts(milk=58, oil=50, cake=60, corn=16, egg=250, sugar=70, cream=100, jam=30, cheese=20),
    '包含100g淡奶油、30g草莓酱与20g奶油奶酪；草莓酱以USDA普通果酱代入。5个鸡蛋按250g估算；少许盐和柠檬汁未计，钠不列入。切块数未记录。',
    'Includes 100 g cream, 30 g strawberry jam and 20 g cream cheese. Generic USDA jam substitutes for the brand; five eggs assumed 250 g. Pinch of salt and lemon omitted, so sodium is not shown. Slice count unrecorded.', ['sodium']),
 'cream-daifuku': (
    {'zh':'仅基础大福皮', 'en':'wrapper only'}, None,
    parts(glutinous=120, corn=30, sugar=15, milk=180, butter=15),
    '只计算基础大福皮120g糯米粉版本；USDA生糯米代入糯米粉。不含奶油夹馅、试做增量或装饰。包数未记录。',
    'Base wrapper with 120 g glutinous rice flour, represented by USDA raw glutinous rice. Cream filling, trial adjustment and garnish are excluded. Piece count unrecorded.', []),
 'cream-egg-tarts': (
    {'zh':'仅蛋挞液', 'en':'custard only'}, None,
    parts(milk=200, cream=200, sugar=45, yolk=72, white=30, condensed=15),
    '只计算蛋挞液，不含现成蛋挞皮；4个蛋黄按72g、1个蛋清按30g。挞皮大小和数量未记录，无法计算每只。',
    'Custard only, excluding purchased tart shells. Four yolks assumed 72 g and one white 30 g. Tart shell size and count were not recorded.', []),
 'cranberry-cream-scones': (
    {'zh':'甜味基础面团', 'en':'sweet base dough'}, None,
    parts(cake=100, cream=100, sugar=10, salt=1, bp=.8),
    '按基础100g面粉和1:1淡奶油计算；不含适量蔓越莓或表面蛋液。成品个数未记录。',
    'Based on 100 g flour and cream at 1:1. Cranberries and egg wash are excluded because amounts vary. Piece count unrecorded.', []),
 'sweet-savory-cream-scones': (
    {'zh':'仅甜味基础面团', 'en':'sweet base dough only'}, None,
    parts(cake=75, cream=60, sugar=10, bp=1),
    '只计算甜味版基础面团；少许盐及巧克力、葡萄干未计。咸味版配料不同，未混入此表；成品个数未记录，钠不列入。',
    'Sweet base dough only. Pinch of salt, chocolate and raisins excluded. Savory version is not mixed into this table; piece count unrecorded. Sodium omitted.', ['sodium']),
 'chestnut-pumpkin-pie': (
    {'zh':'仅派馅', 'en':'filling only'}, None,
    parts(chestnut=100, pumpkin=300, corn=8, egg=50, milk=40),
    '栗子泥按无糖熟栗子、南瓜泥按无盐罐装南瓜代入；Whole Foods现成派皮用量未记录，未计入。切块数未记录。',
    'Chestnut purée represented by unsweetened cooked chestnuts and pumpkin by unsalted canned pumpkin. Purchased Whole Foods crust excluded because its amount is unknown. Slice count unrecorded.', []),
}
PENDING = {
 'black-sesame-four-inch-basque': ('黑芝麻酱营养标签及40–45g糖的实际取值待确认。','Black sesame paste label and actual sugar amount (40–45 g) need confirmation.'),
 'black-sesame-toast': ('带糖黑芝麻酱、开心果酱用量与营养标签待确认。','Sweetened sesame paste and pistachio paste amounts/labels need confirmation.'),
 'black-sesame-tiramisu': ('手指饼干与浸液用量未记录，口味版本也不同。','Ladyfingers and dipping liquid amounts are missing; variants differ.'),
 'black-tea-chestnut-layer-cake': ('有糖栗子泥的品牌营养、红茶牛奶与过滤后奶油的实际用量需核。','Sweetened chestnut purée label and actual infused milk/strained cream amounts need confirmation.'),
 'chocolate-cheesecake-three-layer': ('第三层有马斯卡彭或草莓两个版本，另有可选淋面；所用奶酪与巧克力营养标签待核。','Third layer has mascarpone or strawberry alternatives and an optional glaze; cheese and chocolate labels need confirmation.'),
 'coconut-jelly': ('椰奶一罐的净重及脂肪含量未记录，普通版与MeloMelo版配料不同。','Coconut milk can size/fat content are unknown; ordinary and MeloMelo versions differ.'),
 'custard-cheese-cake-notes': ('奶油奶酪与蛋黄用量带问号，且多层用途待核。','Cream cheese and yolk amounts are questioned, and component assembly is unclear.'),
 'fig-strawberry-basque': ('低脂奶油奶酪、无花果酱的实际标签及草莓酱2小勺重量待确认。','Low-fat cream cheese and fig butter labels plus weight of two teaspoons of strawberry jam need confirmation.'),
 'light-cheesecake-notes': ('纸上奶油奶酪旁注250g，与标准一盒226g不一致；奶油与面粉种类也待核。','Handwritten 250 g cream cheese annotation conflicts with an 8 oz (226 g) brick; cream and flour types also need confirmation.'),
 'matcha-cream-cheese-cookies': ('抹茶粉和装饰草莓酱的用量或营养来源待补；现有配方为带装饰版本。','Matcha and decorative strawberry jam amounts/nutrition source need confirmation.'),
 'matcha-mille-crepe-notes': ('鸡蛋4个与旁注400g冲突，淀粉可选，香草及抹茶奶油用量未记。','Four eggs conflict with an annotated 400 g; starch varies and vanilla/matcha cream amounts are missing.'),
 'matcha-protein-bars': ('加糖开心果酱与乳清蛋白粉标签、牛奶实际50–70g取值待确认。','Sweetened pistachio paste and whey labels plus actual milk amount (50–70 g) need confirmation.'),
 'peach-cream-cheese-macarons': ('桃子味 whipped cream cheese 的产品营养及夹馅实际使用比例待核。','Peach whipped cream cheese label and actual filling used per macaron need confirmation.'),
 'pumpkin-whey-toast': ('乳清蛋白粉及 Protein Plus 牛奶的产品标签需要核对。','Whey isolate and Protein Plus milk product labels need confirmation.'),
 'soft-chocolate-cookies': ('巧克力、坚果或葡萄干300g混合比例及实际白糖30–50g待定。','The 300 g chocolate/nut/raisin mix and actual 30–50 g white sugar amount vary.'),
 'xiaolongbao-notes': ('肉馅肥瘦、调味料和面皮总粉量未确定。','Meat fat ratio, seasoning and total flour for the wrapper are not specified.'),
}
KNOWN_ADDED_SUGAR = {'classic-basque': 40, 'cloud-souffle': 20,
                     'double-skin-milk': 7, 'water-bath-cupcakes': 13,
                     'sea-salt-rolls': 12, 'jujube-sheet-cake': 70,
                     'cream-daifuku': 15, 'cranberry-cream-scones': 10,
                     'sweet-savory-cream-scones': 10}

def read_usda(path):
    with zipfile.ZipFile(path) as z:
        member = next(n for n in z.namelist() if n.endswith('/food_nutrient.csv'))
        wanted = {fdc for profile in PROFILES.values() for fdc, _ in profile[2] if fdc != 'philadelphia'}
        data = defaultdict(dict)
        with z.open(member) as raw:
            for row in csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8')):
                if row['fdc_id'] in wanted and row['nutrient_id'] in KEYS.values() and row['amount']:
                    data[row['fdc_id']][row['nutrient_id']] = float(row['amount'])
    return data

def main(dataset):
    source = read_usda(dataset)
    for name, (scope, servings, ingredients, zh, en, omit) in PROFILES.items():
        totals = {}
        for key, nutrient in KEYS.items():
            if key in omit: continue
            values = []
            for fdc, grams in ingredients:
                if fdc == 'philadelphia':
                    brand = {'calories':100,'protein':2,'carbs':1,'fat':10,'saturatedFat':6,
                             'fiber':0,'sugars':1,'sodium':110,'cholesterol':30}
                    values.append(brand[key] * grams / 226 * 8)
                elif nutrient in source[fdc]:
                    values.append(source[fdc][nutrient] * grams / 100)
                else: break  # unknown is not zero
            else:
                totals[key] = round(sum(values), 1 if key not in ('calories','sodium','cholesterol') else 0)
        assert all(k in totals for k in ('calories','protein','carbs','fat')), name
        if name in KNOWN_ADDED_SUGAR:
            totals['addedSugar'] = KNOWN_ADDED_SUGAR[name]
        recipe_path = ROOT / 'recipes' / f'{name}.json'
        recipe = json.loads(recipe_path.read_text())
        refs = sorted({fdc for fdc, _ in ingredients if fdc != 'philadelphia'})
        recipe['nutrition'] = {'totals': totals, 'note': {'zh':zh + ' 数值为近似估算，食材品牌可改变结果。',
                                                          'en':en + ' Approximate estimate; brands may change values.'},
                               'sources': [{'label':'USDA FoodData Central SR Legacy (April 2018)', 'url':USDA_URL,
                                            'fdcIds':refs}]}
        if scope: recipe['nutrition']['scope'] = scope
        if servings: recipe['nutrition']['servings'] = servings
        if name == 'classic-basque':
            recipe['nutrition']['sources'].append({'label':'Philadelphia Original Cream Cheese 8 oz label', 'url':PHILLY_URL})
            cheese = recipe['sections'][0]['ingredients'][0]
            cheese['amount'] = {'zh':'1盒＝约226g（Philadelphia 原味砖装）', 'en':'1 package ≈ 226 g (Philadelphia Original brick)'}
            cheese['quantity'] = {'value':226,'unit':'g'}
            cheese.pop('certainty',None)
        recipe_path.write_text(json.dumps(recipe,ensure_ascii=False,indent=2)+'\n')
        print(f'{name}: {totals.get("calories")} kcal, {servings or "unknown"} servings, {len(refs)} USDA foods')
    for name,(zh,en) in PENDING.items():
        p=ROOT/'recipes'/f'{name}.json'; d=json.loads(p.read_text()); d['nutrition']={'pending':{'zh':'待核算：'+zh,'en':'Pending calculation: '+en}}; p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    purple=ROOT/'recipes/purple-sweet-potato-ice-buns.json'; d=json.loads(purple.read_text());
    d['nutrition']['note']['zh']=d['nutrition']['note']['zh'].replace('单份为16个平均值','原始估算以16个平均，Scale按比例换算')
    d['nutrition']['note']['en']=d['nutrition']['note']['en'].replace('Per serving averages 16 buns','Base estimate averages 16 buns; Scale adjusts proportionally')
    purple.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')

if __name__ == '__main__':
    main(Path(sys.argv[1]))
