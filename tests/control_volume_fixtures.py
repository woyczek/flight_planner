"""Invented AIXM 4.5 control cells and boundary instructions."""
from html import escape

def vertex(lat='520000N',lon='0110000E',kind='GRC',datum='WGE',extra=''):
    return '<Avx><codeType>'+kind+'</codeType><geoLat>'+lat+'</geoLat><geoLong>'+lon+'</geoLong><codeDatum>'+datum+'</codeDatum>'+extra+'</Avx>'
def vertices():return vertex()+vertex('530000N','0110000E')+vertex('520000N','0120000E')
def uid(i=1,kind='SECTOR',code=None):return '<AseUid mid="'+str(i)+'"><codeType>'+kind+'</codeType><codeId>'+(code or 'ZZSECTOR'+str(i))+'</codeId></AseUid>'
def volume(i=1,kind='SECTOR',code=None,extra='',body=None):
    body=('<txtName>Invented control cell</txtName><codeDistVerLower>STD</codeDistVerLower><valDistVerLower>100</valDistVerLower><uomDistVerLower>FL</uomDistVerLower><codeDistVerUpper>STD</codeDistVerUpper><valDistVerUpper>300</valDistVerUpper><uomDistVerUpper>FL</uomDistVerUpper><Att><codeWorkHr>HX</codeWorkHr></Att>') if body is None else body
    return '<Ase>'+uid(i,kind,code)+body+extra+'</Ase>'
def boundary(i=1,kind='SECTOR',code=None,body=None,boundary_id=None):return '<Abd><AbdUid mid="'+str(boundary_id or i+10000)+'">'+uid(i,kind,code)+'</AbdUid>'+(vertices() if body is None else body)+'</Abd>'
def document(members=None):return '<AIXM-Snapshot version="4.5" effective="2030-01-03T00:00:00Z" created="2029-12-01T10:00:00Z" origin="Invented publisher">'+(volume()+boundary() if members is None else members)+'</AIXM-Snapshot>'
