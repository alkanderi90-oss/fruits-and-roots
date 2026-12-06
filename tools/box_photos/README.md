Box photos (static/img/box-*.jpg) are rendered with headless Chrome from the shop's own bag photos
(cut out of the imported box photos by crop_bags.py; bagmap.py maps product ids to bags, other items use the product photo).
Work folder W: copy static/img/*.jpg and _style.css into W/boxes/, run crop_bags.py W, copy W/bags/*.png into W/boxes/, then
make_boxes.py W . (the shop's own boxes) and make_old.py W . (the imported boxes); resize the PNGs to 800×800 JPG.
Each box has its own grid (bagmap.LAYOUT_OF): hero, 2×2, 3×2, 4×2, 3×3, 4×3.
