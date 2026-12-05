"""Invented mixed ENR subsection evidence, no source value or restriction reused."""
PROFILE={'country':'MODEL STATE','publisher':'MODEL AIS'}


def page(body=None,number=1):
    if body is None:body=['1. OTHER SPECIFICALLY DESIGNATED ROUTES','NIL','2. DESCRIPTION OF FREE ROUTE AIRSPACE (FRA)','2.1. See ENR 8.7 and ENR 9.2.','2.2. A model sensor is required below a model boundary.']
    return '\n'.join(['AIP MODEL STATE','MODEL AIS','ENR 3.3 OTHER ROUTES']+body+['ENR 3.3-'+str(number),'06 JUN 2030','AMDT 17'])
