// Smart Home Model - preliminary layout, NOT measured construction dimensions.
// Units: mm. Replace example values with actual house measurements.
L=900; W=600; H=300; bay=100; rise=140; t=6; roof_t=3;
open_drawer=160; show_roof=true; show_equipment=true;
module b(p,s,c){color(c) translate(p) cube(s);}
module roofside(a,b){color([0.55,0.83,0.92,0.35]) hull(){translate(a) cube([L,roof_t,roof_t]);translate(b) cube([L,roof_t,roof_t]);}}
b([0,0,0],[L,W,t],"BurlyWood");
b([0,0,0],[t,W,bay],"BurlyWood");
b([L-t,0,0],[t,W,bay],"BurlyWood");
b([0,W-t,0],[L,t,bay],"BurlyWood");
b([0,0,bay],[L,W,t],"BurlyWood");
// Sliding tray exits front; illustrative travel only.
b([t+2,-open_drawer,10],[L-2*t-4,W-2*t-4,t],"SlateGray");
for(x=[t+2,L-t-2-t]) b([x,-open_drawer,16],[t,W-2*t-4,45],"SlateGray");
b([t+2,-open_drawer,16],[L-2*t-4,t,60],"SlateGray");
// Walls: front left open for conceptual viewing.
b([0,W-t,bay+t],[L,t,H],"Wheat");
b([0,0,bay+t],[t,W,H],"Wheat");
b([L-t,0,bay+t],[t,W,H],"Wheat");
for(x=[0,L-t]) b([x,0,bay+t+H-25],[t,W,25],"BurlyWood");
if(show_roof){roofside([0,0,bay+t+H],[0,W/2,bay+t+H+rise]);roofside([0,W/2,bay+t+H+rise],[0,W-roof_t,bay+t+H]);}
// Conceptual ridge support and panel placements; actual mount to be engineered.
b([0,W/2-10,bay+t+H+rise-10],[L,20,20],"BurlyWood");
if(show_equipment){
 b([L*.30,W/2-32,bay+t+H+rise+10],[70,64,8],"DimGray");
 b([L*.30+20,W/2-12,bay+t+H+rise+18],[30,24,50],"SlateGray");
 b([L*.30-40,W/2-33,bay+t+H+rise+68],[152,66,4],"MidnightBlue");
 translate([L*.65,W/2,bay+t+H+rise+15]) rotate([45,0,0]) color("MidnightBlue") cube([110,60,4]);
 b([L-65,W*.65,bay+t],[50,62,49],"FireBrick");
 b([L*.55,W-t-14,bay+t+100],[42,14,36],"SeaGreen");
 b([L*.15,W-t-10,bay+t+150],[48,10,38],"DimGray");
 b([10,0,bay+t+H-12],[L-20,8,5],"Gold");
 for(i=[0:3]) b([80+i*105,80-open_drawer,16],[65,40,18],"SeaGreen");
 b([550,80-open_drawer,16],[95,65,35],"Gray");
}
