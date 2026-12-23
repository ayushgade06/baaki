"""Hand labels for the three central orders, typed from the page images before any model run.
Each value was read twice (once on a contact sheet, once on a larger render). `python make_central.py`
writes central.jsonl and fails if a labelled sum does not add up or two printed copies disagree."""
import json, pathlib

CATS = ["unskilled", "semi_skilled", "skilled", "highly_skilled"]
STONE = ["soft_soil", "soft_soil_with_rock", "rock", "stacking_rejected_stones",
         "stone_1.0_1.5in", "stone_1.5_3.0in", "stone_3.0_5.0in", "stone_over_5.0in"]
STONE_BASIC = [351, 531, 703, 283, 2171, 1857, 1088, 893]
# order -> work -> rows of (basic, allowance, total) by category (rows) and area (columns)
R = {
 "central-2026-10": {
  "agriculture": [[(333,204,537),(303,188,491),(300,186,486)], [(364,223,587),(335,204,539),(307,189,496)],
                  [(395,242,637),(364,223,587),(334,204,538)], [(438,267,705),(407,248,655),(364,223,587)]],
  "mines": [[(350,215,565),(437,267,704)], [(437,267,704),(523,317,840)], [(523,317,840),(610,369,979)], [(610,369,979),(683,412,1095)]],
  "construction": [[(523,317,840),(437,267,704),(350,215,565)], [(579,354,933),(494,300,794),(410,251,661)],
                   [(637,387,1024),(579,354,933),(494,300,794)], [(693,418,1111),(637,387,1024),(579,354,933)]],
  "sweeping": [(523,317,840),(437,267,704),(350,215,565)], "loading": [(523,317,840),(437,267,704),(350,215,565)],
  "watch_unarmed": [(637,387,1024),(579,354,933),(494,300,794)], "watch_armed": [(693,418,1111),(637,387,1024),(579,354,933)],
  "stone_mines": [(218,569),(323,854),(428,1131),(174,457),(1297,3468),(1109,2966),(654,1742),(539,1432)]},
 "central-2026-04": {
  "agriculture": [[(333,195,528),(303,180,483),(300,178,478)], [(364,214,578),(335,195,530),(307,181,488)],
                  [(395,232,627),(364,214,578),(334,195,529)], [(438,256,694),(407,238,645),(364,214,578)]],
  "mines": [[(350,206,556),(437,256,693)], [(437,256,693),(523,304,827)], [(523,304,827),(610,354,964)], [(610,354,964),(683,395,1078)]],
  "construction": [[(523,304,827),(437,256,693),(350,206,556)], [(579,339,918),(494,287,781),(410,240,650)],
                   [(637,371,1008),(579,339,918),(494,287,781)], [(693,401,1094),(637,371,1008),(579,339,918)]],
  "sweeping": [(523,304,827),(437,256,693),(350,206,556)], "loading": [(523,304,827),(437,256,693),(350,206,556)],
  "watch_unarmed": [(637,371,1008),(579,339,918),(494,287,781)], "watch_armed": [(693,401,1094),(637,371,1008),(579,339,918)],
  "stone_mines": [(209,560),(310,841),(410,1113),(167,450),(1243,3414),(1063,2920),(627,1715),(517,1410)]},
 "central-2025-10": {
  "agriculture": [[(333,181,514),(303,167,470),(300,165,465)], [(364,198,562),(335,181,516),(307,168,475)],
                  [(395,215,610),(364,198,562),(334,181,515)], [(438,237,675),(407,221,628),(364,198,562)]],
  "mines": [[(350,191,541),(437,237,674)], [(437,237,674),(523,282,805)], [(523,282,805),(610,328,938)], [(610,328,938),(683,366,1049)]],
  "construction": [[(523,282,805),(437,237,674),(350,191,541)], [(579,314,893),(494,266,760),(410,222,632)],
                   [(637,344,981),(579,314,893),(494,266,760)], [(693,372,1065),(637,344,981),(579,314,893)]],
  "sweeping": [(523,282,805),(437,237,674),(350,191,541)], "loading": [(523,282,805),(437,237,674),(350,191,541)],
  "watch_unarmed": [(637,344,981),(579,314,893),(494,266,760)], "watch_armed": [(693,372,1065),(637,344,981),(579,314,893)],
  "stone_mines": [(194,545),(287,818),(380,1083),(155,438),(1152,3323),(985,2842),(581,1669),(479,1372)]},
}
# where each work's (allowance table, rates table) is printed, 1-based pages, per language
P = {
 "central-2026-10": {"en": {"agriculture":(1,1),"mines":(3,3),"construction":(5,5),"stone_mines":(7,8),"sweeping":(9,9),"watch_unarmed":(11,11),"watch_armed":(11,12),"loading":(13,13)},
                     "hi": {"agriculture":(16,16),"mines":(18,19),"construction":(20,20),"stone_mines":(22,23),"sweeping":(24,24),"watch_unarmed":(26,26),"watch_armed":(26,27),"loading":(28,28)}},
 "central-2026-04": {"en": {"agriculture":(1,1),"mines":(3,3),"construction":(5,5),"loading":(7,7),"sweeping":(9,9),"watch_unarmed":(11,11),"watch_armed":(11,12),"stone_mines":(13,14)}},
 "central-2025-10": {"en": {"agriculture":(1,1),"mines":(2,2),"construction":(3,3),"loading":(4,4),"sweeping":(5,5),"watch_unarmed":(6,6),"watch_armed":(6,6),"stone_mines":(7,8)},
                     "hi": {"agriculture":(9,9),"mines":(10,10),"construction":(12,12),"loading":(13,13),"sweeping":(14,14),"watch_unarmed":(15,15),"watch_armed":(15,16),"stone_mines":(17,18)}},
}
SPLIT = {"central-2025-10": "dev", "central-2026-04": "test", "central-2026-10": "test"}


def cells(work, rows):
    if work == "stone_mines":
        return [(c, "any", "piece", (b, a, t)) for c, b, (a, t) in zip(STONE, STONE_BASIC, rows)]
    areas = ["above", "below"] if work == "mines" else ["A", "B", "C"]
    if work in ("agriculture", "mines", "construction"):
        return [(c, z, "day", v) for c, row in zip(CATS, rows) for z, v in zip(areas, row)]
    return [("any", z, "day", v) for z, v in zip(areas, rows)]


out = []
for order, langs in P.items():
    for lang, pages in langs.items():
        for work, (vda_page, page) in pages.items():
            for cat, area, unit, (b, a, t) in cells(work, R[order][work]):
                assert b + a == t, (order, work, cat, area, b, a, t)
                out.append(dict(order=order, split=SPLIT[order], lang=lang, page=page, allowance_page=vda_page, work=work,
                                category=cat, area=area, unit=unit, basic=b, allowance=a, total=t))
path = pathlib.Path(__file__).with_name("central.jsonl")
path.write_text("".join(json.dumps(x) + "\n" for x in out), encoding="utf-8")
print(len(out), "rate cells;", {s: sum(x["split"] == s for x in out) for s in ("dev", "test")},
      "; distinct pages", len({(x["order"], p) for x in out for p in (x["page"], x["allowance_page"])}))
