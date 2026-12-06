"""Bound cumulative raw-source JSON cost before copying XML subtrees."""
from aip_fact_encoding import encoded

MAX_RETAINED_CHARS = 16000000

class SourceBudget:
    def __init__(self, maximum=MAX_RETAINED_CHARS):
        if type(maximum) is not int or not 1<=maximum<=MAX_RETAINED_CHARS:
            raise ValueError('invalid source retention bound')
        self.maximum=maximum;self.used=0

    def raw(self, element):
        # Measure without building child lists or raw trees. Even discarded
        # copies spend their cost; no double ownership or subtree credit.
        cost=0
        for node in element.iter():
            cost+=len(encoded({'tag':node.tag,'attributes':dict(node.attrib),'text':node.text or '', 'children':[], 'tail':node.tail or ''}))+max(0,len(node)-1)
            if self.used+cost>self.maximum:raise ValueError('retained source JSON bound')
        self.used+=cost
        def copy(node):
            return {'tag':node.tag,'attributes':dict(node.attrib),'text':node.text or '', 'children':[copy(c) for c in node], 'tail':node.tail or ''}
        return copy(element)
