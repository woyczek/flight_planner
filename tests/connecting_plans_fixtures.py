"""Invented connecting-plan tables; no coordinates, distances or originals."""
PROFILE={'country':'MODEL STATE','publisher':'MODEL AIS'}
TITLE=['ENR 3.3 Other Routes','ENR 3.3.1 FRA Connecting routes']
DEPARTURE=['ZAAA SID Final','Waypoint','ZAAA FRA Departure Connecting Point Flight Plan']
ARRIVAL=['ZAAB Arrival','Connecting','Point','ZAAB STAR Initial Waypoint Flight Plan']
DIRECT=['ZAAC Arrival Connecting Point Flight Plan']

def page(number=1,body=None,date='03 JAN 30',amdt='003/30',top_date=False):
    body=['Invented district note.']+DEPARTURE+['ZENAA ZENAB ZENAA-Z801-ZENAB-DCT'] if body is None else list(body)
    meta=['AIP MODEL STATE','MODEL AIS','ENR 3.3 - '+str(number)];footer=[date,'AIRAC AMDT '+amdt]
    return '\n'.join(meta+(TITLE if number==1 else [])+(footer+body if top_date else body+footer))

def sample():
    return [page(body=['Invented access restrictions stay unresolved.']+DEPARTURE+[
        'ZENAA (only during invented trial) ZENAB ZENAA-Z801-ZENAB-DCT',
        'ZENAC ZENAA-DCT-ZENAC-DCT',
        'ZENAD ZENAD ZENAD']),
        page(2,ARRIVAL+['ZENAE ZENAF DCT to ZENAE-Z802-ZENAF',
            'ZENAG DCT to ZENAG-Z803-ZENAF',
            '(An invented multi-line restriction',
            'continues on this line.)'],top_date=True),
        page(3,DIRECT+['ZAA DCT ZAA','ZENAH DCT ZENAH'])]
