BAG = {"1806282":"one_banana","1862573":"one_banana","1862563":"fr_mandarin","1806292":"fr_kiwi","1805047":"fr_gapple","1862542":"fr_gapple",
 "1862556":"fr_pear","1806295":"fr_pear","1806283":"fr_orange","1877065":"fr_orange","1862554":"fr_mixapple","1874944":"one_mixapple",
 "1805045":"one_mixapple","1874945":"one_mixapple","1806293":"fr_pomegranate","1862567":"fr_melon","1862570":"fr_grapes","1806291":"fr_pineapple",
 "1829923":"ath_strawberry","1806301":"ath_blueberry","1805061":"veg_eggplant","1805062":"one_bellpepper","1805065":"veg_pepper",
 "1805082":"veg_lemon","1805060":"one_zucchini","1805048":"veg_potato","1805044":"veg_cucumber","1862403":"one_cucumber",
 "1805043":"veg_tomato","1805078":"veg_ginger","1862437":"veg_beet","1805057":"veg_garlic","1805070":"veg_lettuce","1816357":"veg_parsley",
 "1809680":"veg_rocket","1878447":"veg_purslane","1809685":"veg_squash","1805050":"veg_redonion"}
BY_NAME = {"شبت": "veg_dill"}
def tiles(contents):
    """(bag photo or product photo) per item, bag photos first, one tile per photo."""
    out, seen = [], set()
    for c in contents:
        b = BAG.get(c.get("id")) or next((v for k, v in BY_NAME.items() if c["ar"].startswith(k)), None)
        src = f"{b}.png" if b else (c["img"].split("/")[-1].split("?")[0] if c.get("img") else None)
        if src and src not in seen:
            seen.add(src); out.append((0 if b else 1, src))
    return [s for _, s in sorted(out, key=lambda x: x[0])]
