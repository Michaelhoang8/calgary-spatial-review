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

INK='#173f42'; TEAL='#006a65'; MUTED='#5b7270'; PALE='#eaf1ed'

def wrapped(c, text, x, y, width=95, size=10, leading=15, color=MUTED):
    c.setFillColor(HexColor(color)); c.setFont('Helvetica',size)
    for line in textwrap.wrap(text,width=width):
        c.drawString(x,y,line);y-=leading
    return y

def make_report():
    verify(ROOT/'reports')
    data=json.loads((ROOT/'reports/analysis.json').read_text())
    snapshot_date=datetime.fromisoformat(data['sources']['parks']['retrieved_at_utc']).strftime('%d %b %Y').upper()
    database=ROOT/'reports/spatial-review.gpkg'
    parks=gpd.read_file(database,layer='park_metrics')
    paths=gpd.read_file(database,layer='pathways')
    natural=gpd.read_file(database,layer='natural_areas')
    target=ROOT/'runtime/report';target.mkdir(parents=True,exist_ok=True)
    fig,ax=plt.subplots(figsize=(8.6,6.9),dpi=180)
    fig.patch.set_facecolor('#f3f7f4');ax.set_facecolor('#f3f7f4')
    natural.plot(ax=ax,color='#c3d59d',edgecolor='none',alpha=.8)
    parks.plot(ax=ax,color='#76b7a3',edgecolor='#397c6d',linewidth=.13,alpha=.7)
    paths.plot(ax=ax,color='#396f82',linewidth=.25,alpha=.75)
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
    c.setTitle('Calgary parks and mapped pathways - spatial review');c.setAuthor('Independent portfolio analysis')
    def header(page,title):
        c.setFillColor(HexColor(INK));c.rect(0,744,612,48,fill=1,stroke=0)
        c.setFillColor(HexColor('#ffffff'));c.setFont('Helvetica-Bold',11);c.drawString(36,764,'CALGARY / SPATIAL REVIEW')
        c.setFont('Helvetica',9);c.drawRightString(576,764,f'{snapshot_date}  /  {page}')
        c.setFillColor(HexColor(INK));c.setFont('Helvetica',25);c.drawString(36,710,title)
    def footer():
        c.setStrokeColor(HexColor('#cfddd6'));c.line(36,43,576,43)
        c.setFont('Helvetica',8);c.setFillColor(HexColor(MUTED));c.drawString(36,29,'City of Calgary open data | EPSG:32611 | Independent portfolio analysis')
    header(1,'Parks and mapped pathways')
    wrapped(c,'Active, valid source geometry. Line intersections include coincident boundaries; they do not establish park entrances, route connectivity or accessibility.',36,687,108,9,13)
    c.drawImage(ImageReader(target/'overview.png'),36,213,width=540,height=433,preserveAspectRatio=True,anchor='c')
    for x,color,label in [(36,'#76b7a3','Park polygons'),(214,'#c3d59d','Natural areas'),(385,'#396f82','Mapped pathways')]:
        c.setFillColor(HexColor(color));c.rect(x,190,16,6,fill=1,stroke=0);c.setFont('Helvetica',9);c.setFillColor(HexColor(INK));c.drawString(x+23,188,label)
    s=data['summary'];c.setFillColor(HexColor(TEAL));c.setFont('Helvetica',26)
    for x,value in [(36,f"{s['active_parks']:,}"),(224,f"{s['parks_with_mapped_pathways']:,}"),(412,f"{s['unique_pathway_length_inside_parks_m']/1000:,.2f} km")]:c.drawString(x,145,value)
    c.setFont('Helvetica',9);c.setFillColor(HexColor(MUTED))
    for x,label in [(36,'accepted active park polygons'),(224,'with positive mapped line overlap'),(412,'unique linework within park union')]:c.drawString(x,127,label)
    wrapped(c,'The footprint combines source layers published on different dates. It is a spatial inventory, not a field survey or an accessibility assessment. Natural areas are administrative groupings, not a measure of ecological condition.',36,100,112,9,13)
    footer();c.showPage();header(2,'Measurement and source review')
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,670,'One citywide total, without double counting')
    y=wrapped(c,f"Summing each park's pathway length gives {s['sum_of_park_pathway_lengths_m']/1000:,.3f} km. Dissolving all pathway and park geometry before intersecting gives {s['unique_pathway_length_inside_parks_m']/1000:,.3f} km. The {s['sum_minus_union_m']:,.1f} m difference is shared geometry plus sub-metre reporting rounding. Use the union total for a citywide statement.",36,645,98,10,15)
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,y-18,'Source control totals')
    y-=45
    for x,label in [(36,'Layer'),(276,'Retrieved'),(380,'Accepted'),(486,'Excluded')]:c.setFont('Helvetica-Bold',10);c.drawString(x,y,label)
    y-=25
    for name,q in data['quality'].items():
        c.setFont('Helvetica',11);c.setFillColor(HexColor(INK))
        for x,value in [(36,name.replace('_',' ').title()),(276,f"{q['source_rows']:,}"),(380,f"{q['accepted_rows']:,}"),(486,f"{q['excluded_rows']:,}")]:c.drawString(x,y,value)
        y-=25
    invalid=sum(row['reason'].startswith('invalid_geometry') for row in data['excluded'])
    inactive=sum(row['reason']=='outside_active_cohort' for row in data['excluded'])
    y=wrapped(c,f'{invalid:,} invalid geometries are excluded without automatic repair. Another {inactive:,} records are outside the ACTIVE cohort. Every excluded record retains its reason, exact source row ID and hash. All source records reconcile to accepted or excluded records.',36,y-8,98,10,15)
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,y-20,'Verification and interpretation')
    y=wrapped(c,f"All measurements use full-resolution WGS84 / UTM zone 11N geometry in metres. GeoPackage round trips retain coordinates and enforce park-to-pathway foreign keys. An independent geodesic comparison across 100 pathway records found a maximum planar-length difference of {data['geodesic_check']['max_relative_difference']*100:.4f}%. This is a numerical check, not an estimate of source positional accuracy.",36,y-44,98,10,15)
    tiny=sum(p['has_natural_overlap'] and p['natural_m2']==0 for p in data['parks'])
    y=wrapped(c,f'Map display is simplified by 2 m. Unknown positional accuracy and mismatched source dates can affect edge intersections. {tiny} positive natural-area contacts are smaller than the 0.001 square-metre reporting precision and remain flagged for review. Numerical contact does not establish meaningful ecological overlap. Zero mapped overlap does not mean no real-world access.',36,y-8,98,10,15)
    c.setFont('Helvetica',16);c.setFillColor(HexColor(TEAL));c.drawString(36,y-19,'Sources and reproducibility')
    y-=43
    for name,source in data['sources'].items():
        y=wrapped(c,f"{name.replace('_',' ').title()}: {source['catalogue_url']} (data API {source['dataset']})",36,y,108,9,13)
    y=wrapped(c,'Licence: data.calgary.ca/d/Open-Data-Terms/u45n-7awa. Download requests, exact source hashes, source dates, metric contracts and reproduction commands are retained in the repository. The GeoPackage and metric CSV support further GIS review.',36,y-8,112,9,13)
    footer();c.save();print(output)

if __name__=='__main__':make_report()
