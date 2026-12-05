"""Independent compact point pages; no coordinate copied from an original."""
PROFILE={'id':'modelpoints','zone':'xx','kind':'enr','country':'MODEL COUNTRY','publisher':'MODEL AIS','reader':'compact_designators','contents':['points'],'rank':'primary','cadence':'editions','licence':'personal','intake':['deposit-pdf'],'file':'modelpoints_xx_enr_{amendment}_{deposit}.geojson','layout':{'parts':['4.4'],'bounds':[-90,90,-180,180],'coordinateDatum':'WGS84','datumReference':'GEN 2.1 3.1 model reference'}}
HEADERS={
 'five':['Kódové','označení','Name-code','designator','Souřadnice','Coordinates','ATS trať nebo jiná trať','ATS route or other route','FRA relevantní','FRA relevance','Poznámky/ Využití','Remarks / Usage','1 2 3 4 5'],
 'four':['Kódové označenie','Name-code','designator','Zemepisné súradnice','Coordinates','Trate ATS alebo iné trate','ATS route or other route','Poznámky','Remarks','1 2 3 4'],
 'short':['REP COORD REF ATS RTE FRA Relevance RMK','1 2 3 4 5']}


def name(index):
    value=''
    for _ in range(4):value=chr(65+index%26)+value;index//=26
    return 'Z'+value


def page(body=None,number=1,style='five',datum=None,header_after=False,wef=False):
    body=['ZENAA *ZZ 230000.1234S 0450000.5678W Z801 (I)','model usage retained','ZENAB 230100S 0450000W'] if body is None else body
    top=['AIP MODEL COUNTRY','MODEL AIS','ENR 4.4-'+str(number)]
    if wef:top=['AIP LOCAL / MODEL COUNTRY','ENR 4.4 - '+str(number),'WEF 06 JUN 2030','© MODEL AIS 017/2030']
    if number==1:top+=['ENR 4.4 NAME-CODE DESIGNATORS FOR SIGNIFICANT','POINTS','model contextual note']
    if datum:top+=['Datum '+datum]
    content=(body+HEADERS[style]) if header_after else (HEADERS[style]+body)
    return '\n'.join(top+content+([] if wef else ['6 JUN 30','AIRAC AIP AMDT 17/30']))
