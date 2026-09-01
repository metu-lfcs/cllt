from typing import List, Dict, Sequence, Tuple, Any, Callable
import json
import networkx as nx
import itertools
from functools import reduce
import pandas as pd
import re
import sys
import subprocess

import argparse
from pathlib import Path
import yaml

from icecream import ic
ic.configureOutput(includeContext=False)
ic.use_stderr()
ic.enable()

pdebug = lambda x: print(x) or x
cpdebug = lambda x, cond: (print(x) if cond(x) else None) or x

## Utils

def unique(seq):
    acc = []
    for x in seq:
        if not x in acc:
            acc  += [x]
    return acc

def flatten(seq):
    """one level flattener"""
    return reduce(lambda x,y: x+y, seq, [])

def list_isolates(system: List[Dict]) -> None:
    list_of_isolates = [[(g.nodes[i]['text'],g.nodes[i]['id'],g.nodes[i]['dialog']) for i in list(nx.isolates(g))]
                        for g in system]
    list_of_isolates=reduce(lambda x,y:x+y,filter(None,list_of_isolates))
    for item in list_of_isolates:
        print(*item,sep='\t')

def find_precedents(node:int, g:nx.DiGraph) -> List[int]:
    return\
            [n for n in g.nodes() if g.nodes[n]['ant'] == node]

def is_genitive(node: int, g: nx.DiGraph) ->  bool:
    node = g.nodes[node]
    return bool(re.search("n?(i|ı|u|ü)n", g.graph['dialog_text'][node['end']:node['end']+3]))

def is_pronoun(text):
    return (text.lower().startswith(('o','bu','şu','sen','ben','biz','siz','ban','san'))\
            and len(text) < 5) or\
            text.lower().startswith(('onlar','şunlar','bunlar'))

def is_agreement(text):
    return bool(re.match("^(i|ı|u|ü)?(n|m)((i|ı|u|ü)z)?$", text)) or\
            bool(re.match("^s?(i|ı|u|ü)$", text)) or\
            bool(re.match("^l(e|a)r(i|ı)", text))

def search_by_position(g: nx.DiGraph, start:int, end:int) -> List[int]:
    """get the mentions with the positions"""
    return\
            [m for m in g.nodes() if g.nodes[m]['start'] == start and
             g.nodes[m]['end'] == end]

def find_overlaps(g: nx.DiGraph):
    """find overlapping mentions in the dialog g"""
    return\
            unique([x for x in [search_by_position(g, start=g.nodes[m]['start'],
                                end=g.nodes[m]['end']) for m in g.nodes()] if len(x) >=2])

def count_text(system:List[nx.DiGraph], text:str) -> int:
    return\
            len(
                flatten([[mention for mention in dialog if
                                         dialog.nodes[mention]['text'].lower().startswith(text.lower())]
             for dialog in system]))

def count(system:List[nx.DiGraph],
          field:str,
          value:str,
          compare=lambda x,y: x == y,
          list=False) -> int:

    items= flatten([[(dialog.graph['dialog'],mention) for mention in dialog if
                                         compare(dialog.nodes[mention][field],value)]
             for dialog in system])
    return ((lambda x: x) if list else len)(items) 

def entity_nodes(g: nx.DiGraph) -> List:
    return list(filter(lambda node:g.nodes[node]['type'] != 'mention', g.nodes))

def chains(g: nx.DiGraph) -> List[List]:
    def _chain(node: int, g: nx.DiGraph, chain=[]) -> List[List]:
        if list(g.predecessors(node)) == []:
            return chain + [node]
        else:
            return _chain(list(g.predecessors(node))[0], g, chain + [node])
    return [_chain(node, g) for node in entity_nodes(g)]

def entities_in_dialog(g: nx.DiGraph) -> List[int]:
    return list(filter(lambda i: g.nodes[i]['type'] != 'mention', g.nodes)) 

def mentions_in_sentence(sentence_id: int, g: nx.DiGraph) -> List[int]:
    return list(filter(lambda i: g.nodes[i]['sentence']['id'] == sentence_id and g.nodes[i]['type'] in ['mention','target'] , g.nodes))

def coref_sent_mates(node: int, g: nx.DiGraph) -> List[int]:
    """return the ids of mentions coref with node in the same sentence, excluding node itself"""
    dnode: dict = g.nodes[node]
    return list(filter(lambda i: (g.nodes[i]['sentence']['id'] == dnode['sentence']['id']
                                  and
                                  g.nodes[i]['entity'] == dnode['entity']
                                  and
                                  i != node
                                 ), g.nodes))

def entities_in_sentence(sentence_id: int, g: nx.DiGraph) -> List[int]:
    return list(set([g.nodes[mention]['entity'] for mention in mentions_in_sentence(sentence_id, g)]))

def make_file_tag() -> str:
    return subprocess.check_output('date +%F-%H%M', shell=True).strip().decode('ASCII')

def debug(data: Dict) -> Dict:
    """Write the data to a debug file without breaking the functional flow"""
    with open(f'debug-{make_file_tag()}.txt', 'w', encoding='utf-8') as ouf:
        json.dump(data, ouf, indent=4, ensure_ascii=False)
    return data

## Mention Operations

def mention_rank(node: int, g:nx.DiGraph, count=0, mention_filter=lambda _ :True) -> int:
    if (typ := g.nodes[node]['type']) == 'target':
        return count + 1
    elif typ == 'mention':
        return mention_rank(g.nodes[node]['ant'],
                            g,
                            count + (1 if mention_filter(node) else 0),
                            mention_filter)
    else:
        return count

def get_first_mention(node: int, g:nx.DiGraph, result=None) -> int:
    if (type:= g.nodes[node]['type']) in  ['shape','participant']:
        return result
    elif type == 'target':
        return node
    else:
        return get_first_mention(list(g.successors(node))[0], g, node)

def get_last_mention(node: int, g:nx.DiGraph, mention_filter=lambda _ : True) -> int | None:
    if  not g.nodes[node]['pre']:
        return node if mention_filter(node) else None
    else:
        return get_last_mention(g.nodes[node]['pre'], g, mention_filter) or (node if mention_filter(node) else None)

# def word_order(mention: int, g: nx.DiGraph) -> float:
#     sent = g.nodes[mention]['sentence']
#     return (g.nodes[mention]['start'] - sent['start'])/(sent['end']-sent['start'])

def word_order(mention: dict) -> dict:
    sent = mention['sentence']
    mention['wo'] =  0 if (mention['form'] == 'zero' and mention['role'] != 'poss') else ((mention['start'] - sent['start'])/(sent['end']-sent['start']) + 1)
    return mention

def first_mention(m: int, g: nx.DiGraph) -> int:
    """Whether m is the first mention in its sentence to its entity"""
    mention: dict = g.nodes[m]
    all_mentions: list[int] = mentions_in_sentence(mention['sentence']['id'], g)
    coref_mentions: list[int] = [m for m in all_mentions if mention['entity'] == g.nodes[m]['entity']]
    sorted_coref_mentions: list[int] = sorted(coref_mentions, key=lambda m: 0 if (mention['form'] == 'zero' and mention['role'] != 'poss') else mention['start'])
    return 1 if sorted_coref_mentions[0] == m else 0

def mdensity(mention: int,
             g: nx.DiGraph,
             lookback=5,
             strategy='all') -> float:
    """strategy: all, all_s, mentions, sentences"""

    ant_id: int = g.nodes[mention]['ant']
    ant: nx.node = g.nodes[ant_id]
    ref_id = mention
    ref: nx.node = g.nodes[ref_id]
    mrank = mention_rank(ref_id, g)
    first_mention_sentence = g.nodes[get_first_mention(ref_id, g)]['sentence']['id']
    span = ref['sentence']['id'] - first_mention_sentence
    sentence_id = ref['sentence']['id']
    sentences = list(range(sentence_id-lookback, sentence_id) if sentence_id > 5 else range(1, sentence_id))

    match strategy:
        case 'all':
            return 0 if ant['type'] == 'shape' else (mrank-1)/(1 if span == 0 else span)
        case 'all_s':
            return 0 if ant['type'] == 'shape' else len([sid for sid in range(first_mention_sentence,sentence_id) if ref['entity'] in entities_in_sentence(sid, g)])/(1 if span == 0 else span)
        case 'mentions':
            return len([mention# those mentions that refer to the same entity as ref
                        for mention in
                        flatten(# all the mentions in the sentences
                            [mentions_in_sentence(s, g) for s in sentences])
                        if g.nodes[mention]['entity'] == ref['entity']])\
                    /lookback
        case 'sentences':
            return len([sentence for sentence in sentences if ref['entity'] in entities_in_sentence(sentence, g)])/lookback

#     return (g.nodes[mention]['start'] - sent['start'])/(sent['end']-sent['start'])

def tt_sentence(ref: dict, g: nx.DiGraph) -> int:
    return\
     int(
         # speaker of the previous sentence
         [s for s in g.graph['sentences'] if s['id'] == (ref['sentence']['id'] - 1)][0]['speaker']
         !=
         ref['speaker'])

def tt_mention(ref: dict, ant: dict) -> int:
    return int(ref['speaker'] != ant['speaker'])


## Reporters

def report_dialogs(system: List[nx.DiGraph]) -> list[dict[str,Any]]:
    return [g.graph for g in system]

def _diagnose_edges(system: List[nx.DiGraph]) -> None:
    for g in system:
        dialog = g.graph["dialog"]
        for i, j in g.edges:
            e = g.edges[i,j]
            rtype = g.nodes[g.nodes[i]['entity']]['type']
            atype = g.nodes[g.nodes[j]['entity']]['type']
            if rtype == atype == 'participant':
                continue
            if e['asent'] == e['rsent']:
                mates = f"{i}-{j}"
                forms = str(e['rform'])  + str(e['aform'])
                sys.stderr.write(f"{dialog}\t{mates}\t{forms}\n")

def _diagnose_intrasent(system: List[nx.DiGraph]) -> None:
    for g in system:
        dialog = g.graph["dialog"]
        for i, j in g.edges:
            e = g.edges[i,j]
            rtype = g.nodes[g.nodes[i]['entity']]['type']
            atype = g.nodes[g.nodes[j]['entity']]['type']
            if rtype == atype == 'participant':
                continue
            if e['asent'] == e['rsent']:
                mates = f"{e['rsent']}:{i}-{e['asent']}:{j}"
                forms = str(e['rform'])  + str(e['aform'])
                sys.stderr.write(f"Mate: {dialog}\t{mates}\t{forms}\n")
            else:
                refant = f"{e['rsent']}:{i}-{e['asent']}:{j}"
                forms = str(e['rform'])  + str(e['aform'])
                sys.stderr.write(f"NonMate: {dialog}\t{refant}\t{forms}\n")

def _diagnose_multi_mention_sents(system: List[nx.DiGraph]) -> None:
    for g in system:
        dialog = g.graph["dialog"]
        sents = [g.nodes[m]['sentence']['id'] for m in g.nodes if g.nodes[m]['type'] == 'mention']
        mention_sents = {sid: [m for m in g.nodes if g.nodes[m]['sentence']['id'] == sid and g.nodes[m]['type'] == 'mention'] for sid in set(sents)}


def _get_entity_type(node: int, g: nx.DiGraph) -> str:
    return g.nodes[g.nodes[node]['entity']]['type']

def report_edges(system: List[nx.DiGraph], cfg) -> pd.DataFrame:

    # rows = [ g.edges[i,j]
    #         for g in system
    #         for i,j, k in g.edges(data=True) if (
    #             (
    #             cfg.include_participants
    #             or
    #             k['atype'] != 'participant'
    #             )
    #             and
    #             k['atype'] != 'shape'
    #         )]

    rows = []
    for g in system:
        for ref, ant, data in g.edges(data=True):
            assert data['atype'] == g.nodes[ant]['type'], f"Problem in atype"
            assert data['rtype'] == g.nodes[ref]['type'], f"Problem in rtype"
            assert data['aentity'] == g.nodes[ant]['entity'], f"Problem in aentity"
            assert data['rentity'] == g.nodes[ref]['entity'], f"Problem in rentity"
            assert data['aentity'] == data['rentity']
            assert data['aentity_type'] == data['rentity_type'], f"Problem in entity types"
            if (
                # check and apply participant inclusion status
                (cfg.include_participants or data['entity_type'] != 'participant')
                and
                # make sure you have a true coreference rather than first mention
                data['atype'] != 'shape'
                and
                # check and apply sentence mate inclusion status
                (cfg.include_sentence_mates or not data['sentmate'])
            ):
                rows.append(data)

    return\
            pd.DataFrame({
                col: pd.array(
                    [r.get(col, pd.NA) for r in rows],
                    dtype=dtype)
                for col, dtype in cfg.type_schema.items()
                if col in cfg.refs_cols
            })


def report_raw_data(system:List[nx.DiGraph], cfg) -> pd.DataFrame:
    rows = reduce(lambda x,y: x+y,
                  [[g.nodes[i] for i in g.nodes]
                   for g in system])
    cols = list(rows[0].keys())

    return\
            pd.DataFrame({
                col: pd.array(
                    [r.get(col, pd.NA) for r in rows],
                    dtype=dtype)
                for col, dtype in cfg.type_schema.items()
                if col in cols
            })

# def report_raw_data(system:List[nx.DiGraph]) -> pd.DataFrame:
#     return pd.DataFrame(reduce(lambda x,y: x+y, [[g.nodes[i] for i in g.nodes]
#                                                  for g in system]),
#                         columns=['dialog', 'id', 'tag', 'text', 'start',
#                                  'end','wo', 'role', 'form', 'ant', 'pre',
#                                  'out_link', 'in_link', 'sentence_id',
#                                  'speaker', 'type', 'entity'])

def report_chains(system: List[nx.DiGraph]) -> pd.DataFrame:
    return pd.DataFrame(
        reduce(lambda x,y: x+y,
               [[{'dialog': g.name,
                  'chain': list(filter(lambda i: g.nodes[i]['type'] == 'mention',
                                       chain)),
                  'length': len(chain),
                  'root': list(filter(lambda i: g.nodes[i]['type']!= 'mention',
                                     chain))[0],
                  'entity': g.nodes[chain[0]]['entity'],
                  'entity_type': g.nodes[list(filter(lambda i: g.nodes[i]['type']!= 'mention',
                                     chain))[0]]['type']}
                 for chain in chains(g)]
                for g in system])
    )

def report_entity_ranks(system: List[nx.DiGraph]) -> pd.DataFrame:
    return pd.DataFrame([{'dialog':g.name,
                          'entities': sorted(list(map(lambda e: (e, len(list(filter(lambda i: g.nodes[i]['entity']==e and g.nodes[i]['type'] in ['target','mention'],
                                                                                    g.nodes)))),
                                                      entities_in_dialog(g))),
                                             key=lambda x:x[1])}
                         for g in system])

def report_salience_metrics(system: List[nx.DiGraph],
                            form_weights: Dict = {'distance': 424.0,
                                                  'persistence': 1302.0,
                                                  'ant_role': 730.0,
                                                  'pron': 223.0,
                                                  'ant_form': 283.0,
                                                  'ant_wo': 1149.0},
                            role_weights: Dict = {'distance': 402.0,
                                                  'persistence': 283.0,
                                                  'ant_role': 279.0,
                                                  'pron': 157.0,
                                                  'ant_form': 273.0,
                                                  'ant_wo': 400.0},
                            wo_weights: Dict = {'distance': 274.0,
                                                'persistence': 86.0,
                                                'ant_role': 200.0,
                                                'pron': 153.0,
                                                'ant_form': 255.0,
                                                'ant_wo': 304.0}) -> pd.DataFrame:

    def normalize_weights(weights:Dict):
        total = sum(weights.values())
        return {k:v/total for k,v in weights.items()}

    return\
            pd.DataFrame(reduce(lambda x,y: x+y,
                                [[{'distance': distance(node, g),
                                   'persistence': persistence(node,g),
                                   'ant_role': ant_role(node,g),
                                   'pron': pron(node,g),
                                   'ant_form': ant_form(node,g),
                                   'ant_wo': ant_wo(node,g),
                                   'form_score': sum([v*eval(k)(node,g)
                                                         for k,v in
                                                         normalize_weights(form_weights).items()]), 
                                   'role_score': sum([v*eval(k)(node,g)
                                                         for k,v in
                                                         normalize_weights(role_weights).items()]),
                                   'wo_score': sum([v*eval(k)(node,g)
                                                         for k,v in
                                                         normalize_weights(wo_weights).items()]),
                                   'role': g.nodes[node]['role'],
                                   'form': g.nodes[node]['form'],
                                   'wo': g.nodes[node]['wo'],
                                   'id': g.nodes[node]['id'],
                                   'sid': g.nodes[node]['sentence_id'],
                                   'dialog': g.nodes[node]['dialog'],
                                   'type': g.nodes[node]['type']}
                                  for node in g.nodes() if
                                  g.nodes[g.nodes[node]['entity']]['type'] !=
                                   'participant']
                                 for g in system]))

def report_form_rankings(system: List[nx.DiGraph],salience_metrics: pd.DataFrame):
    return\
            pd.DataFrame(reduce(lambda x,y:x+y,
                                [[{'dialog': g.graph['dialog'],
                                   'sentence': s['id'],
                                   'ranking': sentence_to_rank(s['id'],g,salience_metrics,dimension='form')}
                                  for s in g.graph['sentences']
                                ] for g in system]))

def dump_rankings(system: List[nx.DiGraph],
                  salience_metrics: pd.DataFrame,
                  dimension=None,
                  output='txt',
                  rank_filter = lambda x:x):

    def print_ranks(ranks, output):
        if output == 'html':
            print("<p>",g.graph['dialog'],s['id'],"</p>")
            print(gss(g.graph['dialog'],s['id'],g),"<br/><br/>")
            print("<table>",)
            for r in ranks:
                print("<tr>")
                print(f"<td>{r['mention']}</td><td>{r['score']}</td><td>{r['form']}</td><td>{r['role']}</td><td>{r['entity']}</td><td>{r['start']}</td>")
                print("</tr>")
            print("</table>")
        else:
            print(">",g.graph['dialog'],s['id'])
            print(gss(g.graph['dialog'],s['id'],g))
            for r in ranks:
                print(f"{r['mention']}\t{r['score']}\t{r['form']}\t{r['role']}\t{r['entity']}\t{r['type']}\t{r['start']}")

    for g in system:
        for s in g.graph['sentences']:
            ranks = rank_filter(sentence_to_rank(s['id'],g,salience_metrics, dimension=dimension))
            if len(ranks) >= 2:
                print_ranks(ranks,output)

def dump_form_rankings(system: List[nx.DiGraph], salience_metrics: pd.DataFrame):

    clean_ranks = lambda ranks: [k[0] for k in
                                 [sorted(y,key=lambda z: z['start']) for y in
                                  [[x for x in ranks if x['entity'] == e] for e in 
                                   unique([x['entity'] for x in ranks])]]]

    for g in system:
        for s in g.graph['sentences']:
            if len(ranks:= sentence_to_rank(s['id'],g,salience_metrics, dimension='form')) >= 2:
                print("> ",g.graph['dialog'],s['id'],evaluate_form_ranking(ranks),len(ranks))
                print(gss(g.graph['dialog'],s['id'],g))
                for r in ranks:
                    print(r)

def compute_form_accuracy(system: List[nx.DiGraph], salience_metrics: pd.DataFrame, repeated=False):

    if repeated:
        clean_ranks = lambda ranks: [k[0] for k in
                                 [sorted(y,key=lambda z: z['start']) for y in
                                  [[x for x in ranks if x['entity'] == e] for e in 
                                   unique([x['entity'] for x in ranks])]]]
    else:
        clean_ranks = lambda ranks: ranks

    true = 0
    false = 0
    for g in system:
        for s in g.graph['sentences']:
            if len(ranks:=
                   clean_ranks(sentence_to_rank(s['id'],g,salience_metrics, dimension='form'))) >= 2:
                if evaluate_form_ranking(ranks):
                    true+=1
                else:
                    false+=1

    return true/pdebug((false+true))

## Construction

def load_data(file_path) ->  list[dict[str,Any]]:
    with open(file_path, 'r') as inf:
        data: List[Dict] = json.load(inf)
    return [{"dialog_text": dialog["text"],
              "dialog": dialog["dialog"],
              "sentences": dialog["sentences"],
              "mentions": [
                  word_order(
                      fix_role(
                          fix_form(
                              add_types(
                                  mention|{"dialog":dialog["dialog"]}))))
                  for mention in corrections(dialog)['mentions']]}
            for dialog in data]

def add_types(data: Dict) -> Dict:
    """In: Mention data as dict
       Out: Mention data as dict with type field added
    """
    if  data['ant'] is None:
        if data['text'] in ['presenter','operator','presenter, operator']:
            data['type']='participant'
        elif data['text'] in ["pinktr","greentr","redtr","bluetr","yellowtr","blacksq","grey."]:
            data['type']='shape'
        else:
            data['type']='target'
    else:
        data['type']='mention'
    return data

def fix_form(data:Dict) -> Dict:
    """In: Mention data as dict
       Out: Mention data as dict with form field enriched
    """
    if is_pronoun(data['text']):
        data['form'] = 'overt'
    elif data['form'] == 'null':
        data['form'] = 'zero'
    elif data['form'] == 'overt' and\
            data['out_link'] == 's_subj' and\
            data['tag'] == 'nom' and\
            is_agreement(data['text']):
        data['form'] = 'zero'
    else:
        data['form'] = 'fullnp'

    return data

def fix_role(data:Dict) -> Dict:
    """In: Mention data as dict
       Out: Mention data as dict with form field enriched
    """
    if data['out_link'] == 'obj' and data['role'] in ['subj','s_subj']:
        data['role'] = 'obj'
    elif data['out_link'] == 'poss' and data['role'] in ['obj','subj']:
        data['role'] = 'poss'
    elif data['out_link'] == 's_obj' and data['role'] in ['obj','subj']:
        data['role'] = 's_obj'
    elif data['out_link'] == 'subj' and data['role'] in ['obj','unk']:
        data['role'] = 'subj'
    elif data['out_link'] == 's_subj' and\
            data['tag'] == 'nom' and\
            not is_agreement(data['text']) and\
            data['form'] in ['overt','fullnp']:
        data['role'] = 's_subj'
    elif data['type'] == 'shape' or data['type'] == 'participant':
        data['role'] = None
    return data

def fix_role_late(g: nx.DiGraph):

    node_list = list(g.nodes())
    for m in node_list:
        m = g.nodes[m]
        if m['out_link'] == 's_subj' and\
           m['tag'] == 'nom' and\
           not is_genitive(m['ant'], g) and\
           m['role'] != 's_subj':
            m['role'] = 's_subj'
        elif m['tag'] in ['pred','nom'] and\
                m['out_link'] == 's_subj' and\
                is_genitive(m['ant'], g) and\
                m['sentence_id'] == g.nodes[m['ant']]['sentence_id']:
            ant = g.nodes[m['ant']]
            ant['in_link'] = m['in_link']
            ant['pre'] = m['pre']
            for p in find_precedents(m['id'],g):
                g.nodes[p]['ant'] = ant['id']
                g.add_edge(p,ant['id'])
                g.remove_edge(p,m['id'])
            g.remove_edge(m['id'],ant['id'])
            g.remove_node(m['id'])
        elif m['role'] == 'unk':
            m['role'] = 'subj'
    return g

def fix_overlap_poss(g: nx.DiGraph):
    overlaps = find_overlaps(g)
    deletes=[]
    for ol in overlaps:
        if g.nodes[ol[0]]['out_link'] == 'poss' and\
            not any([g.nodes[x]['in_link'] for x in ol]):
                deletes += ol
    deletes = unique(deletes)
    for delete in deletes:
        ant = g.nodes[g.nodes[delete]['ant']]
        ant['role'] = 'poss' if ant['out_link'] == 'coref' else ant['role']
        ant['pre'] = None
        g.remove_edge(delete,g.nodes[delete]['ant'])
        g.remove_node(delete)
    return g

def fix_poss(g: nx.DiGraph) -> nx.DiGraph:
    overlaps = find_overlaps(g)
    node_list = list(g.nodes())
    for node in node_list:
        if g.nodes[node]['out_link'] == 'poss' and not any([node in x for x in overlaps]):
            ant = g.nodes[node]['ant']
            if g.nodes[ant]['sentence_id'] == g.nodes[node]['sentence_id'] and is_genitive(ant,g):
                g.nodes[ant]['pre'] = g.nodes[node]['pre']
                g.nodes[ant]['role'] = 'poss'
                g.nodes[ant]['in_link'] = g.nodes[node]['in_link']
                for p in find_precedents(node,g):
                    g.nodes[p]['ant'] = ant
                    g.add_edge(p,ant)
                    g.remove_edge(p,node)
                g.remove_edge(node,ant)
                g.remove_node(node)
            else:
                g.nodes[node]['form'] = 'zero'
                g.nodes[node]['role'] = 'poss'
    return g

def add_entities(g: nx.DiGraph) -> nx.DiGraph:
    for node in g.nodes:
        g.nodes[node]['entity'] = find_entity(node, g)
    return g

def _improved_ant_wo(node: int, g: nx.DiGraph) -> Dict:
    """Replace node id with the dict of a coreferential one earliest in the sentence, if exists."""
    coref_class: list[int] = coref_sent_mates(node, g)
    return g.nodes[node if not coref_class else sorted(coref_class, key=lambda m: g.nodes[m]['start'])[0]]

def _improved_ant_role(node: int, g: nx.DiGraph) -> Dict:
    """Replace node id with the dict of a coreferential one with a higher role in the sentence, if exists."""
    coref_class: list[int] = [node] + coref_sent_mates(node, g)
    role_hierarchy = {'subj': 5, 'poss': 2, 'obj': 4, 's_obj': 1, 's_subj': 3}
    return g.nodes[sorted(coref_class, key=lambda m: role_hierarchy.get(g.nodes[m]['role'], 0), reverse=True)[0]]


def decorate_edges(g: nx.DiGraph) -> nx.DiGraph:
    attrs = {(i,j):{'aid': j,
                    'rid': i,
                    'aform': (ant := g.nodes[j])['form'],
                    'aformq': {'fullnp':0,'overt':1,'zero':2}[ant['form']],
                    'rform': (ref := g.nodes[i])['form'],
                    'arole': _improved_ant_role(j, g)['role'],
                    'aroleq': {'subj':3, 'obj':1, 'poss': 2}.get(ant['role'], 0),
                    'rrole': ref['role'],
                    'rfm': first_mention(ref['id'],g), # ref is first mention in its sentence
                    # 'awo': ant['wo'],
                    'awo': _improved_ant_wo(j, g)['wo'], # adjusted word order of antecdent
                    'rwo': ref['wo'],
                    'asent': ant['sentence']['id'],
                    'rsent': ref['sentence']['id'],
                    'atype': ant['type'],
                    'rtype': ref['type'],
                    'aentity': ant['entity'],
                    'rentity': ref['entity'],
                    'aentity_type': _get_entity_type(j, g),
                    'rentity_type': _get_entity_type(i, g),
                    'entity_type': _get_entity_type(i, g),
                    'mcomp0': len(list(set(mentions_in_sentence(ref['sentence']['id'],g)) - {i})),
                    'ecomp0': len(list(set(entities_in_sentence(ref['sentence']['id'],g)) - {ref['entity']})),
                    'mcomp1': len(list(set(mentions_in_sentence(ref['sentence']['id'],g) + mentions_in_sentence(ref['sentence']['id']-1,g)) - {i})),
                    'ecomp1': len(list(set(entities_in_sentence(ref['sentence']['id'],g) + entities_in_sentence(ref['sentence']['id']-1,g)) - {ref['entity']})),
                    'mcomp2': len(list(set(mentions_in_sentence(ant['sentence']['id'],g)) - {i})),
                    'ecomp2': len(list(set(entities_in_sentence(ant['sentence']['id'],g)) - {ant['entity']})),
                    'mcomp3': len(list(set(reduce(lambda x,y: x+y, map(lambda x:
                                                              mentions_in_sentence(x,g),
                                                                       (srange:= range(ant['sentence']['id'], ref['sentence']['id']+1)))))
                                 - {i})),
                    'ecomp3': len(list(set(reduce(lambda x,y: x+y, map(lambda x:
                                                              entities_in_sentence(x,g),
                                                              srange)))
                                 - {ref['entity']})),
                    'wdist': len(g.graph['dialog_text'][ant['start']:ref['start']].split()),
                    'sdist': abs(ref['sentence']['id'] - ant['sentence']['id']),
                    'mrank': (mrank := mention_rank(i,g)),
                    'mdensity_a': mdensity(i,g,strategy='all'),
                    'mdensity_as': mdensity(i,g,strategy='all_s'),
                    'mdensity_m': mdensity(i,g,strategy='mentions'),
                    'mdensity_s': mdensity(i,g,strategy='sentences'),
                    'tt_sentence': tt_sentence(ref, g),
                    'tt_mention': tt_mention(ref, ant),
                    'speaker': ref['speaker'],
                    'dialog': g.graph['dialog'],
                    'sentmate': ant['sentence']['id'] == ref['sentence']['id']
                   } for i,j in g.edges}
    nx.set_edge_attributes(g,attrs)
    return g

def find_entity(node: int, g: nx.DiGraph) -> int:
    if g.nodes[node]['type'] != 'mention':
        return node
    elif list(g.successors(node)) != []:
        return find_entity(list(g.successors(node))[0], g)
    else:
        raise TypeError(f"Node {node} is neither mention nor entity in {g.nodes[node]['dialog']}")

def edge_pairs(data: List[Callable]) -> List[Tuple[Callable,Callable]]:
    acc = []
    for x, y in itertools.combinations(data,2):
        if x['ant'] is not None and x['ant'] == y['id']:
            acc += [(x['id'],y['id'])]
        elif y['ant'] is not None and y['ant'] == x['id']:
            acc += [(y['id'],x['id'])]
    return acc

def corrections(data: Dict) -> Dict:
    """eliminate 'cevir, cevir, cevir'"""
    def fix_antecedent(data, mention_id, ant_id):
        mention = [m for m in data['mentions'] if m['id'] == mention_id][0]
        mention['ant'] = ant_id
        mention['out_link'] = 'subj'
        return data

    match data['dialog']:
        case 'burcin3':
            return fix_antecedent(data,92,91)
        case 'baris4':
            return fix_antecedent(data,53,45)
        case 'turgut6':
            return fix_antecedent(data,58,47)
        case 'irem6':
            return fix_antecedent(data,70,65)
        case 'isil8':
            return fix_antecedent(data,19,10)
        case default:
            return data

def to_graph(data:List[Callable]) -> nx.Graph:
    G = nx.DiGraph(dialog=data["dialog"],
                   dialog_text=data["dialog_text"],
                   sentences=data["sentences"],
                   n_sentences=1 + max(map(lambda x: x['id'], data["sentences"])))
    G.add_nodes_from([(dat['id'],dat) for dat in data['mentions']])
    G.add_edges_from(edge_pairs(data['mentions']))

    return\
            decorate_edges(
                fix_role_late(
                    fix_poss(
                        fix_overlap_poss(
                            add_entities(
                                G))))
            )

# Salience

## Topicality

def distance(mention: int, g: nx.DiGraph):
    """backward topicality"""
    return 1 / (g.edges[list(g.edges(mention))[0]]["sdist"] + 1) if g.nodes[mention]['ant'] else 0

def persistence(mention: int, g: nx.DiGraph, asymmetric=True):
    """forward topicality"""
    speaker = g.nodes[mention]['speaker']
    mention_filter=lambda m: g.nodes[m]['speaker'] == speaker
    return\
            (
                ((mention_rank(get_last_mention(mention,g),g) - mention_rank(mention,g))
                 /
                 (len(g.graph["sentences"]) - g.nodes[mention]['sentence_id'] + 1))
                if not asymmetric else
                ((mention_rank(get_last_mention(mention,g,mention_filter=mention_filter),g,mention_filter=mention_filter) -
                  mention_rank(mention,g,mention_filter=mention_filter))
                 /

                 (dist if(dist:= (len(list(filter(lambda s:
                                                  s['speaker']==speaker and
                                                  s['id'] >
                                                  g.nodes[mention]['sentence_id'],g.graph["sentences"])))))
                  > 0 else 1)
                )
            )

## Centering

def ant_role(mention: int, g: nx.DiGraph):
    """backward_centering"""
    gr_score = {'subj':1.2,
                'obj':1.0}.get(g.nodes[g.nodes[mention]['ant']]['role'], 0.8) if g.nodes[mention]['ant'] else 0
    return gr_score/ (g.edges[list(g.edges(mention))[0]]["sdist"]*gr_score + 1) if gr_score else 0

def pron(mention: int, g: nx.DiGraph):
    """forward_centering"""
    pre = g.nodes[mention]['pre']
    return 0 if not pre or\
            (g.nodes[pre]['sentence_id'] - g.nodes[mention]['sentence_id']) > 1 or\
            g.nodes[pre]['form'] == 'fullnp' else 1

## FGD

def ant_form(mention: int, g: nx.DiGraph): 
    """form_fgd"""
    ant = g.nodes[mention]['ant']
    return {'zero': 1.2, 'overt': 1.0, 'fullnp': 0.8}.get(g.nodes[ant]['form'], 0) if ant else 0

def ant_wo(mention: int, g: nx.DiGraph):
    """wo_fgd"""
    ant = g.nodes[mention]['ant']
    if not ant:
        return 0
    # m in the paper
    ant_sent = g.nodes[ant]['sentence']
    ant_host_word_count = len(ant_sent['text'].split()) 
    n_words_prec_ant = len(g.graph['dialog_text'][ant_sent['start']:g.nodes[ant]['start']].split())

    return 0.8 + 0.4*((ant_host_word_count - n_words_prec_ant)/ant_host_word_count)

# Ranking

def evaluate_form_ranking(ranking: List[Tuple], form_dict={'zero':0, 'overt':1,'fullnp':2}):
    forms = [form_dict[x['form']] for x in ranking]
    return reduce(lambda acc, val: (-1,False) if not acc[1] else
                  ((val,True) if val >= acc[0] else (-1,False)),
                  forms, (-1,True))[1]

def sentence_to_rank(sentence_id: int,
                     g: nx.DiGraph,
                     salience_metrics: pd.DataFrame,
                     dimension=None) -> List[Dict]:

    mentions = [{'mention': m,
                 'score': float(salience_metrics.loc[(salience_metrics.dialog==g.graph['dialog'])
                                       & (salience_metrics.id==m),
                                       f'{dimension}_score'].values[0]),
                 'form': g.nodes[m]['form'],
                 'role': g.nodes[m]['role'],
                 'type': g.nodes[m]['type'],
                 'entity': g.nodes[m]['entity'],
                 'start': g.nodes[m]['start']}
                for m in filter(lambda m: g.nodes[g.nodes[m]['entity']]['type'] !=
                      'participant', mentions_in_sentence(sentence_id, g))]
    return sorted(mentions, key=lambda m:m['score'], reverse=True)

def to_disk(system, cfg):

    refs = report_edges(system, cfg)
    whole = report_raw_data(system, cfg)
    dialogs = report_dialogs(system)

    refs.to_parquet(Path(cfg.refs_out), index=False)
    whole.to_parquet(Path(cfg.whole_out), index=False)
    Path(cfg.dialogs_out).write_text(
        json.dumps(dialogs, ensure_ascii=False, indent=2),
        encoding='utf-8')

    print(f"Refs written to {cfg.refs_out}")
    print(f"Whole data written to {cfg.whole_out}")
    print(f"Dialogs written to {cfg.dialogs_out}")

def load_yaml(path: str | None) -> dict:
    if not path:
        return {}
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}

def make_parser():
    p = argparse.ArgumentParser()
    p.add_argument("--cfg")

    p.add_argument("--in",  dest="inp", required=True)
    p.add_argument("--refs-out", dest="refs_out", required=True)
    p.add_argument("--whole-out", dest="whole_out", required=True)
    p.add_argument("--dialogs-out", dest="dialogs_out", required=True)

    # List-valued options: default comes from YAML as a Python list
#     p.add_argument("--drop-cols", dest="drop_cols", nargs="*", default=[])
    p.add_argument("--refs-cols", dest="refs_cols", nargs="*")
    p.add_argument("--include-sent-mates", dest="include_sentence_mates", action="store_true")
    p.add_argument("--include-participants", dest="include_participants", action="store_true")
#     p.add_argument("--drop-na", dest="drop_na", action="store_true")

    return p

def parse_args(argv=None):
    mini = argparse.ArgumentParser(add_help=False)
    mini.add_argument("--cfg")
    cfg_ns, _ = mini.parse_known_args(argv)

    cfg = load_yaml(cfg_ns.cfg)

    p = make_parser()
    p.set_defaults(**(cfg.get('preprocess',{})))
    args = p.parse_args(argv)

    args.type_schema = (cfg.get('type_schema',{}) or {}).get('pandas',{}) or {}

    return args

def main(argv=None):
    args = parse_args(argv)
    inp = Path(args.inp)

    system = [to_graph(x) for x in load_data(file_path=inp)]
    to_disk(system, args)

# def debugg():
#     # _diagnose_edges([to_graph(x) for x in load_data(file_path="/Users/umut/github/cllt/data/raw/raw_data.json")])
#     _diagnose_intrasent([to_graph(x) for x in load_data(file_path="/Users/umut/github/cllt/data/raw/raw_data.json")])

if __name__ == "__main__":
    # debugg()
    main()
