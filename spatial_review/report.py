"""Two-page cartographic review, with explicit measurement and source scope."""
from pathlib import Path
from datetime import datetime
import json
import textwrap

import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from .sources import ROOT
from .build import verify

INK='#1c1a18'; TEAL='#c4161c'; MUTED='#4b4640'; PALE='#eaf1ed'

def wrapped(c, text, x, y, width=95, size=10, leading=15, color=MUTED):
    c.setFillColor(HexColor(color)); c.setFont('Helvetica',size)
    for line in textwrap.wrap(text,width=width):
        c.drawString(x,y,line);y-=leading
    return y

def make_report():
    verify(ROOT/'reports')
    data=json.loads((ROOT/'reports/analysis.json').read_text())
    snapshot_date=datetime.fromisoformat(data['sources']['parks']['retrieved_at_utc']).strftime('%B %d, %Y')
    database=ROOT/'reports/spatial-review.gpkg'
    parks=gpd.read_file(database,layer='park_metrics')
    paths=gpd.read_file(database,layer='pathways')
    natural=gpd.read_file(database,layer='natural_areas')
    target=ROOT/'runtime/report';target.mkdir(parents=True,exist_ok=True)
    fig,ax=plt.subplots(figsize=(8.6,6.9),dpi=180)
    fig.patch.set_facecolor('#ffffff');ax.set_facecolor('#ffffff')
    natural.plot(ax=ax,color='#d9c878',edgecolor='none',alpha=.8)
    parks.plot(ax=ax,color='#9bd48f',edgecolor='#2f7d3b',linewidth=.13,alpha=.7)
    paths.plot(ax=ax,color='#c4161c',linewidth=.3,alpha=.75)
    bounds=parks.total_bounds;x0,y0,x1,y1=bounds
    ax.set_xlim(x0-1500,x1+1500);ax.set_ylim(y0-1000,y1+1500);ax.set_aspect('equal');ax.set_axis_off()
    sx=x0+1800;sy=y0+1700;ax.plot([sx,sx+5000],[sy,sy],color=INK,lw=2);ax.text(sx+2500,sy+500,'5 km',ha='center',fontsize=8,color=INK)
    ax.annotate('N',xy=(x1-1000,y1-500),xytext=(x1-1000,y1-4000),arrowprops={'facecolor':INK,'width':1,'headwidth':6},ha='center',fontsize=10,color=INK)
    chosen=parks[parks['name'].str.upper().str.contains('BOWNESS PARK|NOSE HILL PARK|FISH CREEK',regex=True,na=False)].sort_values('area_m2',ascending=False)
    used=[]
    for _,row in chosen.iterrows():
        if any(row['name'].upper().split(' PARK')[0] in name for name in used):continue
        pt=row.geometry.representative_point();used.append(row['name'].upper())
        ax.annotate(row['name'].title(),(pt.x,pt.y),xytext=(8,8),textcoords='offset points',fontsize=7.5,color=INK,bbox={'facecolor':'white','alpha':.85,'edgecolor':'none','pad':2})
        if len(used)==3:break
    fig.subplots_adjust(0,0,1,1);fig.savefig(target/'overview.png',facecolor=fig.get_facecolor());plt.close(fig)
    output=ROOT/'reports/map-review.pdf';c=canvas.Canvas(str(output),pagesize=(612,792),invariant=1)
    c.setTitle('Parks and paths of Calgary');c.setAuthor('Michael Hoang')
    def header(page,title):
        c.setFillColor(HexColor(INK));c.rect(0,744,612,48,fill=1,stroke=0)
        c.setFillColor(HexColor('#ffffff'));c.setFont('Helvetica-Bold',11);c.drawString(36,764,'Parks and paths of Calgary')
        c.setFont('Helvetica',9);c.drawRightString(576,764,f'{snapshot_date}, page {page} of 2')
        c.setFillColor(HexColor(INK));c.setFont('Helvetica',25);c.drawString(36,710,title)
    def footer():
        c.setStrokeColor(HexColor('#cfddd6'));c.line(36,43,576,43)
        c.setFont('Helvetica',8);c.setFillColor(HexColor(MUTED));c.drawString(36,29,'City of Calgary open data. The city has not checked or approved this.')
    header(1,'How much path is in the parks?')
    wrapped(c,'Every park, path and natural area the city lists as active. A path that crosses a park does not mean there is an entrance, or that it joins up with anything.',36,687,108,9,13)
    c.drawImage(ImageReader(target/'overview.png'),36,213,width=540,height=433,preserveAspectRatio=True,anchor='c')
    for x,color,label in [(36,'#9bd48f','Parks'),(214,'#d9c878','Natural areas'),(385,'#c4161c','Paths')]:
        c.setFillColor(HexColor(color));c.rect(x,190,16,6,fill=1,stroke=0);c.setFont('Helvetica',9);c.setFillColor(HexColor(INK));c.drawString(x+23,188,label)
    s=data['summary'];c.setFillColor(HexColor(TEAL));c.setFont('Helvetica',26)
    for x,value in [(36,f"{s['active_parks']:,}"),(224,f"{s['parks_with_mapped_pathways']:,}"),(412,f"{s['unique_pathway_length_inside_parks_m']/1000:,.2f} km")]:c.drawString(x,145,value)
    c.setFont('Helvetica',9);c.setFillColor(HexColor(MUTED))
    for x,label in [(36,'parks'),(224,'of them have a path inside'),(412,'of path inside parks, counted once')]:c.drawString(x,127,label)
    wrapped(c,'The city updates each map on its own schedule, so they do not all show the same day. Nobody walked these paths to check. A natural area is a label the city uses, not a grade for how healthy it is.',36,100,112,9,13)
    footer();c.showPage();header(2,'Counting, and what was left out')
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,670,'Count each path once')
    y=wrapped(c,f"Add up the path in every park and you get {s['sum_of_park_pathway_lengths_m']/1000:,.3f} km. Count each bit of path once and it is {s['unique_pathway_length_inside_parks_m']/1000:,.3f} km. The {s['sum_minus_union_m']:,.1f} m between them is path that lies in two overlapping parks. Use the smaller number for the whole city.",36,645,98,10,15)
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,y-18,'What was used')
    y-=45
    for x,label in [(36,'City file'),(276,'Records'),(380,'Used'),(486,'Left out')]:c.setFont('Helvetica-Bold',10);c.drawString(x,y,label)
    y-=25
    for name,q in data['quality'].items():
        c.setFont('Helvetica',11);c.setFillColor(HexColor(INK))
        for x,value in [(36,name.replace('_',' ').title()),(276,f"{q['source_rows']:,}"),(380,f"{q['accepted_rows']:,}"),(486,f"{q['excluded_rows']:,}")]:c.drawString(x,y,value)
        y-=25
    invalid=sum(row['reason'].startswith('invalid_geometry') for row in data['excluded'])
    inactive=sum(row['reason']=='outside_active_cohort' for row in data['excluded'])
    y=wrapped(c,f'{invalid:,} shapes are broken, like outlines that cross themselves. They were left out, not guessed at. Another {inactive:,} records are not listed as active. Every one of them is in the download with the reason.',36,y-8,98,10,15)
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,y-20,'How it was measured')
    y=wrapped(c,f"Everything is measured in metres on a flat grid made for this part of the world (UTM zone 11N). Measuring 100 paths on the curved Earth instead changes them by at most {data['geodesic_check']['max_relative_difference']*100:.4f}%. That checks the sums, not how carefully the city drew its maps.",36,y-44,98,10,15)
    tiny=sum(p['has_natural_overlap'] and p['natural_m2']==0 for p in data['parks'])
    y=wrapped(c,f'A path drawn a metre to one side can land outside its park. {tiny} parks touch a natural area by less than 0.001 square metres, which is two outlines rubbing together, so they are flagged. A park with no path on the map may still have one on the ground.',36,y-8,98,10,15)
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,y-19,'Where the data is')
    y-=43
    for name,source in data['sources'].items():
        y=wrapped(c,f"{name.replace('_',' ').title()}: {source['catalogue_url']}",36,y,108,9,13)
    y=wrapped(c,'Used under the City of Calgary Open Data Terms: data.calgary.ca/d/Open-Data-Terms/u45n-7awa',36,y-8,112,9,13)
    footer();c.save();print(output)

if __name__=='__main__':make_report()
