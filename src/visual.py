"""Self-contained PyVis viewer. Bundle the installed vis assets for offline use."""

import json
import re
from functools import lru_cache
from pathlib import Path

import networkx as nx
import pyvis
from pyvis.network import Network

CSS_ROOT = Path(__file__).resolve().parents[1] / "assets" / "css"


@lru_cache(1)
def palette():
    """Share the CSS palette with the iframe and scientific charts."""
    src = (CSS_ROOT / "main.css").read_text(encoding="utf-8")
    return dict(re.findall(r"--([\w-]+)\s*:\s*([^;]+);", src))


def node_color(kind):
    return {
        "GPE": "blue",
        "LOC": "blue",
        "FAC": "blue",
        "PERSON": "yellow",
        "ORG": "green",
    }.get(kind, "red")


def view(g, center=None, radius=2, paths=None, only=False, limit=70, preview=False):
    colors = palette()
    font = colors["font-body"]
    if preview and g:
        # Preview a real neighborhood around the most connected entity.
        center = max(g, key=g.degree)
        radius = 3
        limit = 8
    hot = {(e["subject"], e["object"], e["key"]) for p in paths or [] for e in p}
    nodes = list(dict.fromkeys(x for u, v, k in sorted(hot) for x in (u, v) if x in g))
    if not only:
        if center:
            nodes.insert(0, center)
            nodes.extend(
                nx.single_source_shortest_path_length(
                    g.to_undirected(as_view=True), center, cutoff=radius
                )
            )
        else:
            nodes.extend(
                n
                for n in sorted(g, key=g.degree, reverse=True)
                if g.degree(n) or not g.number_of_edges()
            )
    sub = g.subgraph(list(dict.fromkeys(nodes))[:limit])
    net = Network(height="470px", width="100%", directed=True, cdn_resources="in_line")
    # Small DAGs read better in horizontal lanes than in a force layout.
    positions = {}
    if len(sub) <= 18 and nx.is_directed_acyclic_graph(sub):
        lane = 0
        for comp in sorted(nx.weakly_connected_components(sub), key=len, reverse=True):
            dag = sub.subgraph(comp)
            levels = {}
            # Keep edges short by aligning each source with its earliest successor.
            for n in reversed(list(nx.topological_sort(dag))):
                levels[n] = 1 + max((levels[v] for v in dag.successors(n)), default=-1)
            max_level = max(levels.values())
            for n in nx.topological_sort(dag):
                if dag.out_degree(n) == 0 and dag.in_degree(n):
                    levels[n] = min(levels[u] for u in dag.predecessors(n)) - 1
            layers = [
                sorted(
                    [n for n, k in levels.items() if k == i],
                    key=lambda n: (-dag.out_degree(n), n),
                )
                for i in range(max_level, -1, -1)
            ]
            rows = max(map(len, layers))
            for i, layer in enumerate(layers):

                def barycenter(n, dag=dag, lane=lane, rows=rows):
                    parents = [
                        positions[u]["y"] for u in dag.predecessors(n) if u in positions
                    ]
                    return (
                        sum(parents) / len(parents) if parents else (lane + rows) * 96
                    )

                layer.sort(key=barycenter)
                for j, n in enumerate(layer):
                    positions[n] = {
                        "x": (155 if preview else 205) * i,
                        "y": (104 if preview else 108)
                        * (lane + j + (rows - len(layer)) / 2),
                        "physics": False,
                    }
            lane += rows + 0.2
    for n, d in sub.nodes(data=True):
        fill = colors[node_color(d["kind"])]
        label = d["label"]
        net.add_node(
            n,
            label=label[:30] + ("…" if len(label) > 30 else ""),
            name=label,
            shape="dot",
            size=16 if n == center else 12,
            color={
                "background": fill,
                "border": fill,
                "highlight": {"background": fill, "border": colors["text"]},
                "hover": {"background": fill, "border": colors["text"]},
            },
            borderWidth=1,
            borderWidthSelected=3,
            font={
                "face": font,
                "size": 17,
                "color": colors["text"],
                "strokeWidth": 3,
                "strokeColor": colors["panel"],
            },
            kind=d["kind"],
            refs=d["chunks"],
            **positions.get(n, {}),
        )
    for i, (u, v, k, d) in enumerate(sub.edges(keys=True, data=True)):
        highlighted = (u, v, k) in hot
        if (only or i >= 160) and not highlighted:
            continue
        pred = d["predicate"]
        offset = list(sub[u][v]).index(k)
        curved = sub.number_of_edges(u, v) > 1 or sub.has_edge(v, u)
        net.add_edge(
            u,
            v,
            label=pred.replace("_", " "),
            predicate=pred,
            arrows={"to": {"enabled": True, "scaleFactor": 0.86, "type": "arrow"}},
            arrowStrikethrough=False,
            endPointOffset={"to": 3, "from": 2},
            smooth={
                "enabled": curved,
                "type": "curvedCW" if offset % 2 == 0 else "curvedCCW",
                "roundness": 0.22 + offset * 0.08,
            },
            color={
                "color": colors["yellow" if highlighted else "edge"],
                "highlight": colors["blue"],
                "hover": colors["blue"],
                "inherit": False,
                "opacity": 1,
            },
            width=2.6 if highlighted else 1.5,
            dashes=pred == "co_occurs_with",
            font={
                "face": font,
                "size": 14,
                "align": "middle",
                "color": colors["text"],
                "strokeWidth": 0,
                "background": colors["panel"],
            },
            evidence=f"{d['title']} · {d['chunk']} · sentence {d['sid']}\n{d['sentence']}",
        )
    lib = Path(pyvis.__file__).parent / "templates/lib/vis-9.1.2"

    def dump(obj):
        return json.dumps(obj).replace("<", "\\u003c")

    vars_css = ":root{" + "".join(f"--{k}:{v};" for k, v in colors.items()) + "}"
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8"><style>"""
        + vars_css
        + "#map{height:"
        + ("268" if preview else "455")
        + "px}"
        + """
    *{box-sizing:border-box}
    body{margin:0;background:var(--panel);color:var(--text);font:15px/1.4 var(--font-body)}
    #map{position:relative;overflow:hidden;background:var(--panel)}
    canvas:focus-visible,button:focus-visible{outline:2px solid var(--yellow);outline-offset:-2px}
    #notes{white-space:pre-line;overflow:auto;max-height:116px;padding:10px 12px;background:var(--secondary);border-top:1px solid var(--border)}
    body.compact #notes{display:none}
    body.compact #notes.open{display:block;position:absolute;bottom:0;left:0;right:0;max-height:88px}
    .tools{display:flex;position:absolute;right:1px;top:2px;gap:3px}
    button{background:var(--secondary);color:var(--blue);border:1px solid var(--border);cursor:pointer;min-width:27px;height:26px;font:16px var(--font-body)}
    button:hover{border-color:var(--blue)}
    </style><body class="""
        + ("compact" if preview else "full")
        + """><div id="map"></div>
    <div class="tools"><button aria-label="Zoom in" onclick="zoom(1.22)">+</button><button aria-label="Zoom out" onclick="zoom(.82)">−</button><button onclick="fitGraph()">Fit</button></div>
    <div id="notes" aria-live="polite" tabindex="0">Select an entity or arrow to inspect its evidence.</div>
    <script>"""
        + (lib / "vis-network.min.js").read_text(encoding="utf8")
        + r"""</script><script>
    const nodes=new vis.DataSet("""
        + dump(net.nodes)
        + """), edges=new vis.DataSet("""
        + dump(net.edges)
        + r""");
    const root=document.getElementById('map'), notes=document.getElementById('notes');
    const network=new vis.Network(root,{nodes,edges},{
      layout:{randomSeed:42},interaction:{hover:true,keyboard:{enabled:true,bindToWindow:false}},
      physics:{enabled:nodes.get().some(x=>x.physics!==false),stabilization:{iterations:180},barnesHut:{gravitationalConstant:-6800,springLength:190}},
      edges:{smooth:false}});
    function fitGraph(){network.fit({animation:false});notes.classList.remove('open')}
    function zoom(k){network.moveTo({scale:network.getScale()*k,animation:false})}
    new ResizeObserver(fitGraph).observe(root);
    requestAnimationFrame(fitGraph);
    network.on('click',({nodes:n,edges:e})=>{
      const obj=n.length?nodes.get(n[0]):null;
      const title=obj?obj.name+' · '+obj.kind+' · '+obj.refs.join(', '):'';
      const lines=[...new Set(edges.get(e).map(x=>x.evidence))];
      notes.textContent=[title,...lines].filter(Boolean).join('\n\n') || 'Select an entity or arrow to inspect its evidence.';
      notes.classList.toggle('open',!!(n.length||e.length));notes.scrollTop=0;
    });</script></body></html>"""
    )
