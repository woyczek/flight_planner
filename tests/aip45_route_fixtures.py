"""Invented AIXM 4.5 route/point identities and independently coherent legs."""
from control_volume_fixtures import document

def route(i=1,name='Z1',location='ZZ-ZZ'):
    return '<Rte><RteUid mid="'+str(i)+'"><txtDesig>'+name+'</txtDesig><txtLocDesig>'+location+'</txtLocDesig></RteUid></Rte>'
def point(i=2,name='ZAAAB',latitude='520000N',longitude='0110000E',kind='Dpn',datum='WGE'):
    return '<'+kind+'><'+kind+'Uid mid="'+str(i)+'"><codeId>'+name+'</codeId><geoLat>'+latitude+'</geoLat><geoLong>'+longitude+'</geoLong></'+kind+'Uid><codeDatum>'+datum+'</codeDatum></'+kind+'>'
def leg(i=10,route_id=1,a_id=2,b_id=3,nm='6.0',a_name='ZAAAB',b_name='ZAAAC',a_lat='520000N',b_lat='520600N',kind='Dpn',extra=''):
    ref=lambda mid,name,lat,end:'<'+kind+'Uid'+end+' mid="'+str(mid)+'"><codeId>'+name+'</codeId><geoLat>'+lat+'</geoLat><geoLong>0110000E</geoLong></'+kind+'Uid'+end+'>'
    return '<Rsg><RsgUid mid="'+str(i)+'"><RteUid mid="'+str(route_id)+'"><txtDesig>Z1</txtDesig><txtLocDesig>ZZ-ZZ</txtLocDesig></RteUid>'+ref(a_id,a_name,a_lat,'Sta')+ref(b_id,b_name,b_lat,'End')+'</RsgUid><codeLvl>B</codeLvl><valLen>'+nm+'</valLen><uomDist>NM</uomDist><valTrueTrack>0</valTrueTrack><valMagTrack>358</valMagTrack><valReversTrueTrack>180</valReversTrueTrack><valDistVerLower>100</valDistVerLower><uomDistVerLower>FL</uomDistVerLower><codeDistVerLower>STD</codeDistVerLower><valDistVerUpper>200</valDistVerUpper><uomDistVerUpper>FL</uomDistVerUpper><codeDistVerUpper>STD</codeDistVerUpper>'+extra+'</Rsg>'
def members():return route()+point()+point(3,'ZAAAC','520600N')+leg()
