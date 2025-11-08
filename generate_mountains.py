from PIL import Image, ImageDraw

# dusty rose colors (G2)
far_color = (230,180,190,255)
near_color = (210,130,150,255)

w, h = 600, 200

def make_plateaus(filename, color):
    img=Image.new("RGBA",(w,h),(0,0,0,0))
    d=ImageDraw.Draw(img)
    d.polygon([
        (0,h),(80,140),(150,160),(220,100),(300,130),
        (380,90),(460,120),(540,150),(600,h)
    ], fill=color)
    img.save("assets/" + filename)

make_plateaus("mountain_far.png", far_color)
make_plateaus("mountain_near.png", near_color)

print("Mountains generated in assets ✅")
