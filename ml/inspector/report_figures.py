"""Build maps, evidence figures and PDF for the Şekeroba retrospective inspector example."""
from pathlib import Path
import json
import os
import xml.etree.ElementTree as ET

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
import pandas as pd
import rasterio
from scipy.interpolate import RegularGridInterpolator
from shapely.ops import substring
from pyproj import Transformer

from sekeroba_image_tracking import railway, RAW, OUT, CRS, ROOT

WORK = ROOT / "data/work/inspector_brief"
FIGURE_DIR = Path(os.environ.get("RAILWATCH_FIGURE_DIR", WORK)).expanduser().resolve()
BLUE, GREEN, RED = "#23577a", "#95bfb6", "#ef643f"
INK, MUTED, PALE = "#13283a", "#506878", "#edf3f4"
TRACK, ANCHOR, _ = railway()
BEGIN = ANCHOR - 2200
CHAIN = np.arange(0, 4401, 100)
RG = pd.read_csv(OUT / "radar_14_21_era5_set_controls.csv")
BR = pd.read_csv(OUT / "radar_brightness_controls.csv")
CO = pd.read_csv(OUT / "radar_coherence_controls.csv")
OP = pd.read_csv(OUT / "optical_iqr_controls.csv")
for table in (RG, BR, CO, OP):
    table["km"] = (table.center_m + 2200) / 1000


def select(table, **conditions):
    for column, value in conditions.items():
        table = table[table[column].eq(value)]
    return table.sort_values("km")


def recommendations():
    flags = pd.DataFrame({
        "Range": select(RG, track=21, direction="range").set_index("km").outside_iqr.eq(True),
        "Azimuth": select(RG, track=21, direction="azimuth").set_index("km").outside_iqr.eq(True),
        "VH": select(BR, track=21, metric="VH").set_index("km").flagged.eq(True),
    })
    accepted = np.flatnonzero(flags.sum(axis=1).ge(2))
    spans = np.split(accepted, np.flatnonzero(np.diff(accepted) != 1) + 1)
    return [(max(0, CHAIN[s[0]]-50), min(4400, CHAIN[s[-1]]+50), flags.iloc[s])
            for s in spans if len(s) >= 3]


SPANS = recommendations()
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TO_LL = Transformer.from_crs(CRS, 4326, always_xy=True)


def stable_save(fig, name):
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURE_DIR / (name + ".png"), dpi=205, facecolor="white")
    plt.close(fig)


def shake_grid(event, query):
    tree = ET.parse(RAW / f"{event}_shakemap.xml").getroot()
    fields = {n.attrib["name"]: int(n.attrib["index"])-1 for n in tree if n.tag.endswith("grid_field")}
    values = np.fromstring(next(n.text for n in tree if n.tag.endswith("grid_data")), sep=" ")
    values = values.reshape(-1, len(fields))
    lons = np.unique(values[:, fields["LON"]])
    lats = np.unique(values[:, fields["LAT"]])
    order = np.lexsort((values[:, fields["LON"]], values[:, fields["LAT"]]))
    mmi = values[order, fields["MMI"]].reshape(len(lats), len(lons))
    return RegularGridInterpolator((lats,lons), mmi, bounds_error=False, fill_value=np.nan)(query)


def regional_map():
    fig, ax = plt.subplots(figsize=(9, 7.05), layout="constrained")
    ax.set_facecolor("#e5f0f4")
    base = gpd.read_file(WORK / "countries.zip").cx[33.85:40.15,34.45:40.1]
    base.plot(ax=ax, facecolor="#f6f5ef", edgecolor="#87999d", linewidth=.6)
    lon, lat = np.meshgrid(np.linspace(34,40,721), np.linspace(34.6,40,649))
    query = np.stack((lat,lon), axis=-1)
    intensity = np.fmax(shake_grid("us6000jllz", query), shake_grid("us6000jlqa", query))
    ax.contourf(lon, lat, intensity, [6,7,8,12], colors=["#f5d598","#f2ac77","#e87b62"], alpha=.76, zorder=3)
    ax.contour(lon, lat, intensity, [6], colors=["#a36a4d"], linewidths=[.75], zorder=4)
    routes = json.loads((WORK / "region_rail.json").read_text())
    ax.add_collection(LineCollection(routes, colors="#294c58", linewidths=.65, alpha=.84, zorder=5))
    cities = [(35.32,37.00,"Adana"),(34.64,36.80,"Mersin"),(37.38,37.06,"Gaziantep"),
              (36.93,37.58,"Kahramanmaraş"),(38.31,38.35,"Malatya"),(38.79,37.16,"Şanlıurfa"),
              (36.16,36.20,"Antakya"),(37.16,36.20,"Aleppo"),(36.71,34.73,"Homs"),
              (36.58,35.93,"Idlib"),(36.5,38.72,"Kayseri"),(39.22,38.68,"Elazığ")]
    for x,y,label in cities:
        ax.scatter(x,y,s=9,c=INK,zorder=8)
        ax.annotate(label,(x,y),xytext=(3,4),textcoords="offset points",fontsize=8,color=INK,zorder=8,
                    bbox=dict(facecolor="white",edgecolor="none",alpha=.67,pad=.7))
    for x,y,label,offset in [(37.014,37.226,"M7.8",(12,-15)),(37.203,38.011,"M7.5",(10,0))]:
        ax.scatter(x,y,marker="*",c="#912e32",edgecolors="white",linewidth=.8,s=140,zorder=9)
        ax.annotate(label,(x,y),xytext=offset,textcoords="offset points",weight="bold",fontsize=9,zorder=10)
    footprint = substring(TRACK, BEGIN-250, BEGIN+4650).buffer(120)
    tr = gpd.GeoSeries([footprint],crs=CRS).to_crs(4326)
    tr.plot(ax=ax,facecolor=BLUE,edgecolor="white",linewidth=.45,zorder=10)
    cx,cy=tr.geometry.iloc[0].centroid.coords[0]
    ax.annotate("Satellite assessment\nfootprint",(cx,cy),xytext=(-104,5),textcoords="offset points",
                fontsize=8,weight="bold",color=BLUE,zorder=11,ha="right",va="center",
                bbox=dict(facecolor="white",edgecolor=BLUE,pad=3),arrowprops=dict(arrowstyle="-",color=BLUE))
    ix=ax.inset_axes([.675,.035,.30,.27])
    tr.plot(ax=ix,facecolor="#dbecea",edgecolor=BLUE,linewidth=1.4)
    route_ll=gpd.GeoSeries([substring(TRACK,BEGIN-250,BEGIN+4650)],crs=CRS).to_crs(4326)
    route_ll.plot(ax=ix,color=INK,linewidth=1)
    minx,miny,maxx,maxy=tr.total_bounds
    ix.set(xlim=(minx-.008,maxx+.008),ylim=(miny-.004,maxy+.004),xticks=[],yticks=[],title="Footprint detail")
    ix.title.set_fontsize(8)
    ix.set_facecolor("#f7faf9")
    ax.text(35.0,39.68,"TÜRKİYE",weight="bold",fontsize=10,color=MUTED)
    ax.text(38.14,35.18,"SYRIA",weight="bold",fontsize=10,color=MUTED)
    ax.set(xlim=(33.92,40.08),ylim=(34.54,40.03),aspect=1/np.cos(np.deg2rad(37.3)))
    ax.tick_params(labelsize=8, length=0, colors=MUTED)
    ax.set_xticks(range(34,41),[f"{v}°E" for v in range(34,41)])
    ax.set_yticks(range(35,41),[f"{v}°N" for v in range(35,41)])
    ax.spines[:].set_color("#9aaeb6")
    stable_save(fig,"regional")


def satellite_map():
    meta=json.loads((WORK/"background_source.json").read_text())
    bands=[]
    for name in ("red","green","blue"):
        with rasterio.open(RAW/f"brief_{meta['date']}_{name}.tif") as f:
            bands.append(f.read(1))
            bounds=f.bounds
    rgb=np.moveaxis(np.stack(bands),0,-1)
    rgb=np.clip((rgb-350)/3100,0,1)**.72
    route=substring(TRACK,BEGIN,BEGIN+4400)
    minx,miny,maxx,maxy=route.bounds
    middle=(minx+maxx)/2
    half=max(1875,(maxx-minx)/2+600)
    fig,ax=plt.subplots(figsize=(8.6,8.0),layout="constrained")
    ax.imshow(rgb,extent=(bounds.left,bounds.right,bounds.bottom,bounds.top))
    ax.plot(*TRACK.xy,color="#27383b",linewidth=2.6,dashes=(3,2),zorder=5)
    ax.plot(*route.xy,color="#172633",linewidth=5.3,zorder=6)
    ax.plot(*route.xy,color="#f7faf5",linewidth=3.2,zorder=7)
    for letter, (first, end, _) in zip(LETTERS, SPANS):
        part=substring(TRACK,BEGIN+first,BEGIN+end)
        ax.plot(*part.xy,color="#502923",linewidth=7,zorder=8)
        ax.plot(*part.xy,color="#ff825a",linewidth=4.6,zorder=9)
        p=TRACK.interpolate(BEGIN+(first+end)/2)
        ax.annotate(letter,(p.x,p.y),xytext=(48,5),textcoords="offset points",zorder=12,
                    ha="center",va="center",fontsize=12,weight="bold",color="white",
                    bbox=dict(boxstyle="round,pad=.33",fc="#942f24",ec="white",lw=1),
                    arrowprops=dict(arrowstyle="-",color="white",linewidth=1.1))
    for km in [0,1,2,3,4,4.4]:
        p=TRACK.interpolate(BEGIN+km*1000)
        ax.scatter(p.x,p.y,s=19,color="white",edgecolors=INK,zorder=11)
        ax.text(p.x-145,p.y,f"{km:g} km",ha="right",va="center",fontsize=8,color="white",zorder=12,
                bbox=dict(boxstyle="round,pad=.24",fc="#13283a",ec="none",alpha=.90))
    mx=middle-half+220
    my=miny-340
    ax.plot([mx,mx+500],[my,my],color="white",lw=3,zorder=11)
    ax.text(mx+250,my+80,"500 m",color="white",ha="center",weight="bold",
            bbox=dict(fc=INK,alpha=.72,ec="none",pad=1.8),zorder=12)
    ax.annotate("N",xy=(.94,.96),xytext=(.94,.895),xycoords="axes fraction",ha="center",
                color="white",weight="bold",arrowprops=dict(arrowstyle="->",color="white",lw=1.4))
    ax.set(xlim=(middle-half,middle+half),ylim=(miny-510,maxy+510),aspect="equal")
    ax.axis("off")
    stable_save(fig,"satellite")


def evidence(name, panels, units, ratio, symmetric=False):
    nrows=len(panels)//2
    fig, axes=plt.subplots(nrows,2,figsize=(9.4,ratio),sharex=True,sharey="row",squeeze=False,
                            layout="constrained")
    for ax,(title, table,value,lo,hi) in zip(axes.flat,panels,strict=True):
        for first,end,_ in SPANS:
            ax.axvspan(first/1000,end/1000,color=RED,alpha=.09,lw=0,zorder=0)
        lower=-table[hi] if symmetric else table[lo]
        ax.fill_between(table.km,lower,table[hi],color=GREEN,alpha=.65,linewidth=0,zorder=1)
        if symmetric:
            ax.axhline(0,color="#c4cdcc",lw=.7,zorder=2)
        ax.plot(table.km,table[value],"-o",color=BLUE,lw=1.5,ms=2.7,zorder=3)
        ax.set(xlim=(0,4.4),xticks=range(5))
        ax.set_title(title,loc="left",fontweight="bold",fontsize=11,color=INK)
        if name=="phase":
            ax.set_ylim(0,1)
        ax.grid(axis="y",alpha=.21,zorder=0)
        ax.spines[["top","right"]].set_visible(False)
        ax.tick_params(labelsize=9,colors=MUTED)
    for ax,unit in zip(axes[:,0],units,strict=True):
        ax.set_ylabel(unit,fontsize=9,color=INK)
    for ax in axes[-1,:]:
        ax.set_xlabel("Distance from south end (km)",fontsize=9,color=INK)
    stable_save(fig,name)


def figures():
    regional_map()
    satellite_map()
    evidence("optical",[(f"{chip} m matching window",select(OP,chip_m=chip),"event_m","lower_m","upper_m")
                         for chip in (320,480)],["Horizontal difference (m)"],2.65)
    evidence("phase",[(f"Track {t}",select(CO,track=t),"value","lower","upper")
                       for t in (14,21)],["Coherence"],2.65)
    evidence("offsets",[(f"Track {t} · {d}",select(RG,track=t,direction=d),"event",None,"iqr_upper_m")
                          for d in ("range","azimuth") for t in (14,21)],["Signed difference (m)"]*2,5.35,True)
    evidence("brightness",[(f"Track {t} · {b}",select(BR,track=t,metric=b),"value","lower","upper")
                             for b in ("VV","VH") for t in (14,21)],["Median change (dB)"]*2,5.35)



if __name__ == "__main__":
    figures()
