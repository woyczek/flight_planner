"""Invented seven/eight/ten-column ENR 4.1 source tables."""
from html import escape
HEADERS={7:['Name of station (VOR/VAR)','Id','Frequency (CH)','Hours of operation','Geographical Coordinates','ELEV DME antenna','Remarks'],8:['Name of Station/ MAG Var/ VOR Declination','Id','Frequency (CH)','Hours of operation','Co-ordinates','ELEV DME antenna','FRA Relevance','Remark / Usage'],10:['Station','Service','ID','FREQ','HOR','Coordonnées Coordinates','ALT','Situation','Exploitant','Observations']}
def row(i=0,style=8,position=None,attrs='',values=None):
    ident='Z%04d'%i
    position=position or ('52°00\'00.0"N 011°00\'00.0"E 60NM FL250' if style==10 else '520000N 0110000E')
    if values is None:
        values=['Invented station',ident,'115.250 MHz','HX',position,'500 FT','Invented note.']
        if style==8:values.insert(6,'I')
        if style==10:values=['Invented station','VOR-DME',ident,'115.250 MHz','HX',position,'500 FT','Invented location','Invented operator','Invented note.']
    source_id=('NAV-VORDME-'+ident if style==8 else ('SP-' if style==7 else 'NAV-')+ident+'-VORDME')
    return '<tr id="'+source_id+'" '+attrs+'>'+''.join('<td>'+escape(v)+'</td>' for v in values)+'</tr>'
def page(rows=None,style=8):
    return '<html><head><title>Invented ENR 4.1</title></head><body><table><tr>'+''.join('<th>'+escape(v)+'</th>' for v in HEADERS[style])+'</tr><tr>'+''.join('<td>'+str(i+1)+'</td>' for i in range(style))+'</tr>'+(row(style=style) if rows is None else rows)+'</table></body></html>'
