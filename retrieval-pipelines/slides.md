---
theme: seriph
colorSchema: dark
background: /orbit.png
title: Designing High-Performance Retrieval Pipelines Using Qdrant
info: |
  ## Designing High-Performance Retrieval Pipelines Using Qdrant

  A deep dive into data modeling, indexing, quantization, hybrid search,
  multi-stage queries, relevance shaping, and evaluation with Qdrant.
class: text-center
routerMode: hash
drawings:
  persist: false
transition: slide-left
mdc: true
duration: 50min
---

<div
  v-motion
  :initial="{ y: -50, opacity: 0 }"
  :enter="{ y: 0, opacity: 1, transition: { duration: 800 } }"
  class="glass p-8 mx-auto max-w-3xl"
>

<div class="kicker mb-3">Deep dive</div>

<h1 class="glow !text-4xl !leading-tight" style="-webkit-text-fill-color: white; background: none;">Designing High-Performance Retrieval Pipelines Using Qdrant</h1>

</div>

<div
  v-motion
  :initial="{ y: 50, opacity: 0 }"
  :enter="{ y: 0, opacity: 1, transition: { delay: 300, duration: 800 } }"
  class="text-xl mt-6 opacity-90"
>

From chunk to ranked answer: fast, accurate, and affordable

</div>

<div
  v-motion
  :initial="{ scale: 0, opacity: 0 }"
  :enter="{ scale: 1, opacity: 1, transition: { delay: 800, duration: 500 } }"
  @click="$slidev.nav.next"
  class="mt-10 py-1 cursor-pointer"
  hover:bg="white op-10"
>
  Let's build a pipeline <carbon:arrow-right />
</div>

<div class="abs-br m-6 text-xl">
  <a href="https://github.com/qdrant/qdrant" target="_blank" class="slidev-icon-btn">
    <carbon:logo-github />
  </a>
</div>

<!--
Welcome everyone. Today is a deep dive on retrieval, the part of a RAG or search system that decides what the model or the user actually gets to see.

The plan: we walk a query through a full pipeline, stage by stage, and at each stage I show you the Qdrant knobs that matter, what they cost, and how to measure whether they helped.

Everything I show is runnable against a recent Qdrant release (1.19 and later), and the code is the Python client unless noted.
-->

---
transition: fade-out
---

# What does "high-performance" mean?

Four axes. You never maximize all of them at once, you pick a point.

<div grid="~ cols-4 gap-4" class="mt-8">

<div v-click class="card">
  <div class="stat">p99</div>
  <h3>Latency</h3>
  <p class="text-sm opacity-80">Tail latency, not the average. Users feel the slowest request.</p>
</div>

<div v-click class="card">
  <div class="stat">QPS</div>
  <h3>Throughput</h3>
  <p class="text-sm opacity-80">Queries per second per node at an acceptable latency.</p>
</div>

<div v-click class="card red">
  <div class="stat">recall@k</div>
  <h3>Quality</h3>
  <p class="text-sm opacity-80">Did the right chunks make it into the top k? nDCG, MRR.</p>
</div>

<div v-click class="card red">
  <div class="stat">GB / $</div>
  <h3>Cost</h3>
  <p class="text-sm opacity-80">RAM is the bill. Disk is cheap, RAM is not.</p>
</div>

</div>

<div v-click class="takeaway mt-10">
Every technique in this talk moves you along these axes. The skill is knowing which direction, and by how much.
</div>

<!--
Before we optimize anything, let's agree on what we are optimizing.

[click] Latency. Talk about p99, not p50. A pipeline with a great median and a terrible tail feels broken.

[click] Throughput. How many queries a node can serve before latency degrades.

[click] Quality. Usually recall at k for the retrieval stage, and nDCG or MRR when ranking order matters.

[click] Cost. For vector search, cost is mostly RAM. A 30 gigabyte index in RAM costs very differently from 30 gigabytes on NVMe.

[click] Every slide from here on is a trade on these four axes. Quantization trades quality for cost. Reranking trades latency for quality. Keep this picture in mind.
-->

---
transition: slide-up
---

# Anatomy of a retrieval pipeline

<div class="mt-2 space-y-4">

<div class="lane">
  <div class="lane-title">Offline: ingestion</div>
  <div class="flow">
    <div class="node flex-1">Documents</div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Chunk<small>structure-aware</small></div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Embed<small>dense + sparse + multi</small></div><carbon:arrow-right class="arrow" />
    <div class="node db flex-1">Qdrant collection</div>
  </div>
</div>

<div class="lane">
  <div class="lane-title">Online: one query</div>
  <div class="flow">
    <div class="node flex-1">Query</div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Embed</div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Retrieve<small>prefetch</small></div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Fuse<small>RRF / DBSF</small></div><carbon:arrow-right class="arrow" />
    <div class="node red flex-1">Rerank<small>MaxSim / cross-enc</small></div><carbon:arrow-right class="arrow" />
    <div class="node red flex-1">Shape<small>boost, MMR, group</small></div><carbon:arrow-right class="arrow" />
    <div class="node db flex-1">LLM / UI</div>
  </div>
</div>

</div>

<div class="grid grid-cols-6 gap-2 mt-6 text-xs text-center">
  <div class="card">1. Data modeling</div>
  <div class="card">2. Indexing</div>
  <div class="card">3. Memory</div>
  <div class="card red">4. Hybrid + multi-stage</div>
  <div class="card red">5. Relevance shaping</div>
  <div class="card red">6. Measure + operate</div>
</div>

<!--
Here is the pipeline we will build. The top half runs offline: we chunk documents, embed them, possibly with several models, and write them into a collection.

The bottom half runs per query: embed the query, retrieve candidates, fuse multiple retrievers, rerank, then shape the final list with business logic like freshness or diversity.

The key Qdrant insight: almost all of the online half can run inside Qdrant, in a single request, through the Query API. That removes network hops, which is often where latency hides.

The six boxes at the bottom are our agenda.
-->

---
layout: section
---

<div class="kicker">Part 1</div>

# Data modeling and ingestion

<p class="opacity-70">Decisions you make once, and pay for on every query</p>

<!--
Part one. These are decisions you make at ingestion time. They are expensive to change later because changing them means re-indexing.
-->

---
layout: two-cols
layoutClass: gap-8
---

# Chunking sets the ceiling

No index tuning recovers a chunk that was cut in the wrong place.

<v-clicks>

- **Size**: too small loses context, too large dilutes the embedding
- **Overlap**: 10 to 20% helps boundary sentences, costs storage
- **Structure-aware**: split on headings, code blocks, tables, not just characters
- **Retrieval unit is not the return unit**: search small chunks, return the parent section

</v-clicks>

<div v-click class="takeaway mt-6">
Tools like Chonkie give you recursive, semantic, and table-aware chunkers so this stage is not hand-rolled.
</div>

::right::

<div v-click="2">

### Carry context in the payload

```python
models.PointStruct(
    id=chunk_id,
    vector={"dense": dense_vec},
    payload={
        "doc_id": "handbook-v3",
        "section": "Billing > Refunds",
        "chunk_index": 12,
        "text": chunk_text,
        "parent_text": section_text,
        "lang": "en",
        "updated_at": "2026-11-02T10:00:00Z",
        "tenant": "acme",
    },
)
```

<p class="text-sm opacity-70">Every field you want to filter, group, or boost on later must be in the payload now.</p>

</div>

<!--
Retrieval quality has a ceiling, and chunking sets it. If the answer to a question is split across two chunks, no amount of HNSW tuning will fix that.

[click] Size: small chunks give precise embeddings but lose context. Large chunks keep context but the embedding becomes an average of too many ideas.

[click] Overlap helps sentences on boundaries.

[click] Structure-aware splitting is the biggest win in practice. Split on headings and keep tables and code blocks intact.

[click] And the trick many teams miss: the unit you search does not have to be the unit you return. Search small, precise chunks, then return the parent section to the LLM.

[click] Store that context in the payload: document id, section path, chunk index, parent text, timestamps, tenant. Every field you will filter, group, or boost on later needs to be here at write time.

[click] I am biased here, but libraries like Chonkie handle the structure-aware part for you.
-->

---

# The Qdrant data model

One point can carry several representations of the same chunk.

<div class="grid grid-cols-[1.35fr_1fr] gap-6">

```python {*|1-2|4-6|7-14|16-19|*}{maxHeight:'340px'}
client.create_collection(
    collection_name="docs",
    vectors_config={
        # first-stage retrieval
        "dense": models.VectorParams(
            size=768, distance=models.Distance.COSINE),
        # late-interaction reranker, never searched directly
        "colbert": models.VectorParams(
            size=128,
            distance=models.Distance.COSINE,
            multivector_config=models.MultiVectorConfig(
                comparator=models.MultiVectorComparator.MAX_SIM),
            hnsw_config=models.HnswConfigDiff(m=0),  # no graph
        ),
    },
    sparse_vectors_config={
        "bm25": models.SparseVectorParams(
            modifier=models.Modifier.IDF),  # IDF at query time
    },
)
```

<div class="space-y-3 text-sm">
  <div class="card"><span class="pill">dense</span> Semantic meaning. Searched through HNSW.</div>
  <div class="card"><span class="pill">sparse</span> Exact terms. Inverted index, IDF computed by Qdrant.</div>
  <div class="card red"><span class="pill red">multivector</span> One vector per token. Used to rerank, so <code>m=0</code> skips the graph.</div>
  <div class="card"><span class="pill">payload</span> JSON for filters, boosts, grouping.</div>
</div>

</div>

<!--
This is the most important code slide in part one. A single point in Qdrant can hold several named vectors.

[click] We create one collection.

[click] A dense vector for semantic search. This one gets an HNSW graph.

[click] A ColBERT multivector: one 128-dimensional vector per token. We use it only to rerank a small candidate set, so we set m equal to zero, which tells Qdrant not to build an HNSW graph for it. That saves a lot of RAM and makes ingestion much faster.

[click] And a sparse vector for BM25, with the IDF modifier, so Qdrant computes inverse document frequency from the collection at query time instead of you baking it in at write time.

The point: dense, sparse, and late-interaction representations live side by side, so one query can use all three.
-->

---

# Choosing a vector datatype

Storage precision is a collection-level decision. Pick it before you load 100M points.

| Datatype | Bytes / dim | 768-d vector | Use it when |
| :-- | :-- | :-- | :-- |
| `float32` | 4 | 3.0 KB | Default. Full precision. |
| `float16` | 2 | 1.5 KB | Most modern embeddings lose almost nothing at half precision. |
| `uint8` | 1 | 768 B | Your model already emits int8 embeddings. |
| `turbo16` | 2 | 1.5 KB | Recall of float32 at half the size. |
| `turbo8` | 1 | 768 B | Recall close to float32 at one quarter the size. |
| `turbo4` <span class="pill red">1.19</span> | 0.5 | 384 B | Storage is the main constraint. No full-precision copy to rescore from. |

<div v-click class="takeaway mt-6">
Datatype controls the <b>stored</b> vectors. Quantization (Part 3) adds a <b>second, smaller</b> copy for fast scoring. You can combine both.
</div>

<!--
The datatype decides how the original vectors are stored on disk.

float32 is the default. float16 halves storage, and for most modern embedding models the recall difference is negligible. Measure it on your data, but it is often free money.

uint8 is for models that already output integer embeddings.

The turbo datatypes are Qdrant's TurboQuant storage formats. turbo4, added in 1.19, stores half a byte per dimension and keeps no full-precision copy. That is the most compact option, but you cannot rescore against originals because they do not exist.

[click] Keep these two ideas apart: the datatype is how you store the vectors. Quantization, which we cover in part three, is an additional compact copy used for fast first-pass scoring.
-->

---
layout: two-cols
layoutClass: gap-8
---

# Bulk ingestion

During a big load, HNSW building competes with writes for CPU.

````md magic-move {lines: true}
```python
# 1. create with indexing deferred
client.create_collection(
    collection_name="docs",
    vectors_config=vectors_config,
    optimizers_config=models.OptimizersConfigDiff(
        indexing_threshold=0,  # no HNSW yet
    ),
)
```

```python
# 2. stream points in parallel batches
client.upload_points(
    collection_name="docs",
    points=points,       # an iterator is fine
    batch_size=256,
    parallel=4,          # worker processes
)
```

```python
# 3. turn indexing back on, wait for green
client.update_collection(
    collection_name="docs",
    optimizers_config=models.OptimizersConfigDiff(
        indexing_threshold=10000,  # KB, the default
    ),
)
info = client.get_collection("docs")
print(info.status)  # yellow, then green
```
````

::right::

<div class="mt-2 space-y-3 text-sm">

<div v-click class="card">
<h3>Why defer?</h3>
Building one big graph at the end is cheaper than rebuilding many small ones as segments merge.
</div>

<div v-click class="card">
<h3>The catch</h3>
While indexing is off, searches are full scans. Only defer when nothing queries the collection during the load.
</div>

<div v-click class="card red">
<h3>Payload indexes first</h3>
Create payload indexes <b>before</b> the upload. HNSW uses them to add filter-aware links (Part 2).
</div>

<div v-click class="card">
<h3>Windows / macOS</h3>
Wrap <code>parallel</code> uploads in <code>if __name__ == "__main__":</code> or workers can hang.
</div>

</div>

<!--
Ingestion speed matters more than people think, because you will re-index more often than you plan to: new embedding model, new chunking, new schema.

Step one: create the collection with indexing threshold zero. Qdrant stores the points but does not build HNSW graphs yet.

[click] Step two: upload in parallel batches. upload_points accepts an iterator, so you can stream from disk without holding everything in memory.

[click] Step three: set the threshold back to the default of ten thousand kilobytes. The optimizer now builds the graph once. Watch the collection status: yellow while optimizing, green when done.

[click] Why: building the graph once at the end is cheaper than continuously rebuilding as segments merge.

[click] The catch: until indexing is on, queries are brute force.

[click] And the ordering rule: create payload indexes before you upload. I explain why in a few slides.

[click] Small gotcha: on Windows and macOS, parallel uses processes, so you need the main guard.
-->

---

# Embeddings close to the data

Let Qdrant run the models, so the client sends text, not vectors.

<div class="grid grid-cols-2 gap-6">

<div>

```python {*|4|5-6}
points = [
    models.PointStruct(id=i, payload={"text": t}, vector={
        "dense": models.Document(
            text=t, model="BAAI/bge-small-en"),
        "bm25": models.Document(
            text=t, model="Qdrant/bm25"),
    })
    for i, t in enumerate(texts)
]
client.upsert("docs", points=points)
```

```python
client.query_points(
    "docs",
    query=models.Document(text=q, model="Qdrant/bm25"),
    using="bm25",
    limit=10,
)
```

</div>

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>Same model at write and read</h3>
One place defines the model name. No drift between your indexer and your query service.
</div>

<div v-click class="card">
<h3>BM25 on the server</h3>
<code>Qdrant/bm25</code> tokenizes, stems, and removes stopwords server-side. Since 1.19 you can turn language processing off for code, SKUs, or multilingual text.
</div>

<div v-click class="card red">
<h3>Trade-off</h3>
Embedding cost moves to the database tier. For heavy dense models, a dedicated GPU embedding service may still win.
</div>

</div>

</div>

<!--
The Python client and Qdrant Cloud both support Document objects: you send text plus a model name, and the embedding happens for you. Locally that runs through FastEmbed in the client. On Qdrant Cloud it can run server-side.

[click] Here we produce a dense embedding and a BM25 sparse vector from the same text.

[click] The query side uses the exact same model string.

[click] The real benefit is consistency: one model name, no mismatch between the indexer and the query service. That bug, indexing with one model and querying with another, is far more common than it should be.

[click] BM25 is computed on the server. In 1.19 you can disable stemming and stopwords, which matters for code search and product identifiers.

[click] The trade-off is that embedding compute now lives in your database tier. For big dense models, you may still want a separate GPU service.
-->

---
layout: section
---

<div class="kicker">Part 2</div>

# Indexing internals

<p class="opacity-70">HNSW, filters, and multitenancy</p>

<!--
Part two. How Qdrant finds neighbors fast, and why filters are the hard part.
-->

---
layout: two-cols
layoutClass: gap-8
---

# HNSW in 60 seconds

A layered proximity graph. Search greedily descends from sparse top layers to the dense bottom layer.

<svg viewBox="0 0 410 270" class="w-full mt-2">
  <rect x="8" y="13" width="394" height="62" rx="10" fill="rgba(133,71,255,0.06)" stroke="rgba(133,71,255,0.25)" stroke-dasharray="4 4"/>
  <text x="16" y="27" fill="#b9a3ff" style="font-size:9px; font-family: ui-sans-serif, system-ui" letter-spacing="1">Layer 2: few nodes, long jumps</text>
  <line x1="40" y1="45" x2="205" y2="45" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <rect x="8" y="103" width="394" height="62" rx="10" fill="rgba(133,71,255,0.06)" stroke="rgba(133,71,255,0.25)" stroke-dasharray="4 4"/>
  <text x="16" y="117" fill="#b9a3ff" style="font-size:9px; font-family: ui-sans-serif, system-ui" letter-spacing="1">Layer 1</text>
  <line x1="40" y1="135" x2="95" y2="135" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <line x1="95" y1="135" x2="205" y2="135" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <line x1="205" y1="135" x2="315" y2="135" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <rect x="8" y="193" width="394" height="62" rx="10" fill="rgba(133,71,255,0.06)" stroke="rgba(133,71,255,0.25)" stroke-dasharray="4 4"/>
  <text x="16" y="207" fill="#b9a3ff" style="font-size:9px; font-family: ui-sans-serif, system-ui" letter-spacing="1">Layer 0: every point, short links</text>
  <line x1="40" y1="225" x2="95" y2="225" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <line x1="95" y1="225" x2="150" y2="225" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <line x1="150" y1="225" x2="205" y2="225" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <line x1="205" y1="225" x2="260" y2="225" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <line x1="260" y1="225" x2="315" y2="225" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <line x1="315" y1="225" x2="370" y2="225" stroke="rgba(185,163,255,0.45)" stroke-width="1.5"/>
  <path d="M95 225 Q150.0 247 205 225" fill="none" stroke="rgba(185,163,255,0.35)" stroke-width="1.5"/>
  <path d="M260 225 Q315.0 247 370 225" fill="none" stroke="rgba(185,163,255,0.35)" stroke-width="1.5"/>
  <path d="M40 45 L205 45 L205 135 L315 135 L315 225 L260 225" fill="none" stroke="#dc244c" stroke-width="2.5" stroke-dasharray="6 4"/>
  <circle cx="40" cy="45" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="40" y="48.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">A</text>
  <circle cx="205" cy="45" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="205" y="48.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">D</text>
  <circle cx="40" cy="135" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="40" y="138.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">A</text>
  <circle cx="95" cy="135" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="95" y="138.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">B</text>
  <circle cx="205" cy="135" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="205" y="138.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">D</text>
  <circle cx="315" cy="135" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="315" y="138.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">F</text>
  <circle cx="40" cy="225" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="40" y="228.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">A</text>
  <circle cx="95" cy="225" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="95" y="228.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">B</text>
  <circle cx="150" cy="225" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="150" y="228.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">C</text>
  <circle cx="205" cy="225" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="205" y="228.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">D</text>
  <circle cx="260" cy="225" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="260" y="228.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">E</text>
  <circle cx="315" cy="225" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="315" y="228.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">F</text>
  <circle cx="370" cy="225" r="11" fill="#1a1433" stroke="#8547ff" stroke-width="1.5"/>
  <text x="370" y="228.5" text-anchor="middle" fill="#ece6ff" style="font-size:10px; font-family: ui-sans-serif, system-ui">G</text>
  <circle cx="275" cy="252" r="6" fill="#dc244c"/>
  <text x="286" y="256" fill="#ffc2cf" style="font-size:10px; font-family: ui-sans-serif, system-ui">query</text>
  <text x="40" y="78" text-anchor="middle" fill="#ffc2cf" style="font-size:9px; font-family: ui-sans-serif, system-ui">entry</text>
</svg>

::right::

<div class="mt-12 space-y-4">

<div v-click class="card">
<span class="pill">m</span> <b>links per node</b> (default 16)<br/>
<span class="text-sm opacity-80">Higher: better recall, more RAM, slower build.</span>
</div>

<div v-click class="card">
<span class="pill">ef_construct</span> <b>build-time beam</b> (default 100)<br/>
<span class="text-sm opacity-80">Higher: better graph, slower indexing. No query cost.</span>
</div>

<div v-click class="card red">
<span class="pill red">hnsw_ef</span> <b>query-time beam</b><br/>
<span class="text-sm opacity-80">Per request. The cheapest recall knob you have.</span>
</div>

```python
client.query_points("docs", query=vec, using="dense",
    search_params=models.SearchParams(hnsw_ef=128),
    limit=10)
```

</div>

<!--
HNSW: hierarchical navigable small world. Think of it as a skip list for vectors. The red dashed line is one search.

Top layers have few nodes and long edges, so you jump across the space quickly. You greedily walk toward the query, drop a layer, repeat, until you reach layer zero, where every point lives with short, precise links.

[click] m is the number of links per node. It drives recall and memory. Doubling m roughly doubles graph memory.

[click] ef_construct is the beam width while building. It costs indexing time only, so if you can afford slower builds, raise it.

[click] hnsw_ef is the beam width at query time, and you set it per request. That makes it the cheapest knob for recall: you can even use a higher ef for premium queries and a lower one for autocomplete.
-->

---

# Tuning HNSW: what each knob costs

<div class="grid grid-cols-[1.4fr_1fr] gap-6">

<div>

| Change | Recall | Query latency | RAM | Build time |
| :-- | :-: | :-: | :-: | :-: |
| `m` 16 → 32 | ⬆ | ⬆ slight | ⬆⬆ | ⬆⬆ |
| `ef_construct` 100 → 256 | ⬆ | same | same | ⬆⬆ |
| `hnsw_ef` 64 → 256 | ⬆ | ⬆⬆ | same | same |
| `m` 16 → 0 | n/a (no graph) | full scan | ⬇⬇ | ⬇⬇ |

<div class="text-sm opacity-80 mt-4">

Graph memory on layer 0 is roughly **N × 2m × 4 bytes**.
At 10M points and `m=16`: about **1.3 GB** on top of the vectors.

</div>

<div v-click class="takeaway mt-4">
Tune in this order: <code>hnsw_ef</code> at query time first, then <code>ef_construct</code>, and touch <code>m</code> last.
</div>

</div>

<div v-click>

### Measure against exact search

```python
ann = client.query_points("docs", query=v,
    using="dense", limit=10).points

exact = client.query_points("docs", query=v,
    using="dense", limit=10,
    search_params=models.SearchParams(
        exact=True)).points  # brute force

recall = len({p.id for p in ann}
           & {p.id for p in exact}) / 10
```

<p class="text-sm opacity-70"><code>exact=True</code> bypasses HNSW. It is your ground truth for index recall.</p>

</div>

</div>

<!--
Here is the cost table. Increasing m improves recall but is expensive in memory and build time. ef_construct only costs build time. hnsw_ef only costs query time.

m equals zero is a real option: no graph at all. We used it for the ColBERT vectors, and you will see it again for multitenancy.

A rough memory rule: layer zero stores about 2m links per point at four bytes each. Ten million points with m 16 is about 1.3 gigabytes of graph.

[click] My tuning order: start with hnsw_ef because it is free to change. Then ef_construct, which only costs a rebuild. Change m last.

[click] And measure. Run the same query with exact equals true, which bypasses HNSW and does brute force. The overlap is your ANN recall. This isolates index quality from embedding quality: if exact search returns bad results, no HNSW tuning will help.
-->

---

# The filtering problem

"Find similar documents **where tenant = acme and lang = de**"

<div grid="~ cols-3 gap-4" class="mt-6">

<div v-click class="card">
<h3>Post-filter</h3>
Search top-k, then drop non-matching results.
<div class="mt-2 text-sm text-red-300">Restrictive filter: you get 2 results instead of 10.</div>
</div>

<div v-click class="card">
<h3>Pre-filter</h3>
Find matching IDs, brute-force score them.
<div class="mt-2 text-sm text-red-300">Loose filter: scoring millions of vectors.</div>
</div>

<div v-click class="card red">
<h3>Qdrant: filterable HNSW</h3>
Filter <b>during</b> graph traversal, plus extra links per indexed payload value so the graph stays connected.
<div class="mt-2 text-sm text-green-300">Correct k, at HNSW speed.</div>
</div>

</div>

<div v-click class="mt-8 grid grid-cols-[1fr_1.2fr] gap-6 items-center">

<div class="text-sm">

**The query planner** uses payload index cardinality to choose:

- few matches: payload index, then exact scoring
- many matches: filtered HNSW traversal

</div>

<div class="takeaway">
No payload index on a filtered field means no cardinality estimate and no filter-aware links. Index every field you filter on, before you upload.
</div>

</div>

<!--
Filters are where vector databases differ the most.

[click] Post-filtering: search, then throw away results that do not match. With a restrictive filter, you ask for ten and get two.

[click] Pre-filtering: find all matching IDs, then brute-force them. Correct, but if the filter matches half the collection, you are scanning millions of vectors.

[click] Qdrant filters during graph traversal, and when you create a payload index, the HNSW build adds extra edges between points sharing a value. That keeps the graph navigable even when the filter removes most nodes.

[click] On top of that, a query planner estimates how many points match using the payload index. Few matches: it skips the graph and scores them exactly. Many matches: filtered HNSW.

Both mechanisms depend on payload indexes existing. That is why I said create them before uploading: the extra links are built at indexing time.
-->

---

# Payload indexes

<div class="grid grid-cols-[1fr_1.1fr] gap-6">

<div>

| Type | Typical filter |
| :-- | :-- |
| `keyword` | `tenant = "acme"`, prefix match <span class="pill red">1.19</span> |
| `integer` | `year >= 2024`, exact lookup |
| `float` | `price < 20.0` |
| `bool` | `is_public = true` |
| `datetime` | `updated_at > now - 7d` |
| `geo` | within radius / polygon |
| `text` | full-text token match |
| `uuid` | ID lookup, less RAM than keyword |

</div>

<div>

```python
client.create_payload_index(
    "docs", field_name="tenant",
    field_schema=models.KeywordIndexParams(
        type=models.KeywordIndexType.KEYWORD,
        is_tenant=True,          # co-locate on disk
    ),
)
client.create_payload_index(
    "docs", field_name="updated_at",
    field_schema=models.DatetimeIndexParams(
        type=models.DatetimeIndexType.DATETIME,
        is_principal=True,       # most queries filter on time
    ),
)
```

<div class="text-sm mt-3 space-y-2">
<div><span class="pill">is_tenant</span> keyword / uuid: stores each tenant's points together.</div>
<div><span class="pill">is_principal</span> integer / float / datetime: storage optimized for the field most queries filter by.</div>
</div>

</div>

</div>

<!--
The index types map to the filter shapes you would expect. Keyword for exact match, and as of 1.19, prefix matching on keyword fields. Integer and float for ranges, datetime for time windows, geo, full-text, and uuid, which uses less memory than storing IDs as keywords.

Two flags worth knowing. is_tenant, on a keyword or uuid field, tells Qdrant to physically group each tenant's points, which makes per-tenant queries read less data.

is_principal, on numeric or datetime fields, is for the one field almost every query filters by, such as a timestamp in a logs or news search.
-->

---

# Multitenancy at scale

<div class="grid grid-cols-2 gap-8">

<div>

### One collection, many tenants

```python {*|4|8-12}
client.create_collection(
    "docs",
    vectors_config=vectors_config,
    hnsw_config=models.HnswConfigDiff(payload_m=16, m=0),
)
# no global graph; one graph per tenant value

client.create_payload_index(
    "docs", "tenant",
    models.KeywordIndexParams(
        type=models.KeywordIndexType.KEYWORD,
        is_tenant=True))
```

<div class="text-sm mt-2 opacity-80">
Only when every query filters by tenant. A cross-tenant search on this collection has no graph to use.
</div>

</div>

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>Why not a collection per tenant?</h3>
Thousands of collections means thousands of sets of segments, optimizers, and metadata. Overhead grows per tenant, not per point.
</div>

<div v-click class="card">
<h3>Per-tenant BM25 statistics <span class="pill red">1.19</span></h3>
IDF can be scoped to a tenant, so one huge tenant's vocabulary does not distort everyone else's scores.
</div>

<div v-click class="card red">
<h3>Big tenants</h3>
When one tenant outgrows the shared shards, move it to a dedicated shard with custom sharding / tiered multitenancy.
</div>

</div>

</div>

<!--
Multitenancy is a performance topic because the naive solution, a collection per customer, falls over at a few thousand tenants.

[click] The recommended pattern: one collection. Set m to zero, which disables the global graph, and payload_m to 16, which builds a graph per value of the tenant field.

[click] Then a keyword index with is_tenant. Indexing is now much faster because each tenant's graph is small, and queries only touch that tenant's graph.

The warning: only do this if every query filters by tenant.

[click] Why not separate collections: each collection has fixed overhead. That overhead scales with tenant count, not data size.

[click] New in 1.19: BM25 IDF statistics can be computed per tenant, which fixes keyword scoring when tenants have very different vocabularies.

[click] And when a single tenant becomes huge, you can promote it to its own shard.
-->

---
layout: section
---

<div class="kicker">Part 3</div>

# Memory and quantization

<p class="opacity-70">RAM is the bill</p>

<!--
Part three is about cost. For most teams, the RAM bill is what forces architectural changes.
-->

---

# Memory math

<div class="grid grid-cols-[1fr_1.3fr] gap-8 items-start">

<div>

<div class="card text-center py-6">
  <div class="text-sm opacity-70">Rule of thumb</div>
  <div class="text-2xl font-mono mt-2">N × dim × 4 B × 1.5</div>
  <div class="text-xs opacity-60 mt-2">vectors + graph + overhead</div>
</div>

<div class="card mt-4 text-center py-6">
  <div class="text-sm opacity-70">10M chunks, 768 dims, float32</div>
  <div class="stat mt-2">≈ 46 GB</div>
  <div class="text-xs opacity-60 mt-1">30.7 GB is raw vectors alone</div>
</div>

</div>

<div>

### What the vectors cost at 10M × 768

| Representation | Size | vs float32 |
| :-- | --: | --: |
| float32 originals | 30.7 GB | 1× |
| float16 originals | 15.4 GB | 2× |
| scalar int8 | 7.7 GB | 4× |
| TurboQuant 4-bit | 3.8 GB | 8× |
| binary 2-bit | 1.9 GB | 16× |
| binary 1-bit | 0.96 GB | 32× |

<div v-click class="takeaway mt-4">
The pattern for scale: keep a <b>small copy in RAM</b> for scoring, keep the <b>full copy on disk</b> for rescoring.
</div>

</div>

</div>

<!--
Let's do the math. Number of vectors, times dimensions, times four bytes, times about one and a half for the graph and overhead.

Ten million chunks of 768 dimensions: 30 gigabytes of raw vectors, about 46 with overhead. That is a big, expensive machine, and ten million chunks is not a big corpus.

The table on the right shows the same vectors under different compression. Binary quantization at one bit is under a gigabyte.

[click] This leads to the core pattern for scale. Keep a small, compressed copy in RAM for the fast first pass. Keep the originals on disk, and only read a few of them to rescore the top candidates.
-->

---

# The quantization menu

<div class="grid grid-cols-[1.4fr_1fr] gap-6">

<div>

| Method | Compression | Notes |
| :-- | :-: | :-- |
| **Scalar** int8 | 4× | Safe default. Tiny recall loss. |
| **Binary** 1-bit | 32× | Fastest. Best on high-dim models (≥1024). |
| **Binary** 1.5-bit | ~21× | Middle ground. |
| **Binary** 2-bit | 16× | Represents zeros explicitly. Better for small dims. |
| **Product** | up to 64× | Highest compression, slower, lowest recall. |
| **TurboQuant** bits8 → bits1 | 4× → 32× | `bits4` default: ~scalar recall at 2× the compression. |

<div v-click class="takeaway mt-4">
Quantization error depends on your embedding model. Always benchmark on your data; the docs say the same.
</div>

</div>

<div>

```python
# scalar: the conservative choice
quantization_config=models.ScalarQuantization(
    scalar=models.ScalarQuantizationConfig(
        type=models.ScalarType.INT8,
        quantile=0.99,
    ))
```

```python
# TurboQuant 4-bit
quantization_config=models.TurboQuantization(
    turbo=models.TurboQuantQuantizationConfig(
        bits=models.TurboQuantBitSize.BITS4,
    ))
```

```json
// binary, 2 bits per dimension
"quantization_config": {
  "binary": { "encoding": "two_bits" }
}
```

</div>

</div>

<!--
Here is the menu.

Scalar int8 is the safe default: four times smaller, and recall loss you usually cannot measure.

Binary is the extreme: one bit per dimension, thirty-two times smaller, and scoring becomes XOR and popcount, which is extremely fast. It works best on high-dimensional models. For smaller models, the 1.5-bit and 2-bit encodings recover a lot of accuracy because they can represent values near zero.

Product quantization compresses the most but is slower and loses the most recall.

TurboQuant is Qdrant's newer family. The 4-bit default gives recall similar to scalar at twice the compression, so it is a strong default for new collections.

[click] The caveat: how much a method hurts depends on your embedding model's value distribution. Benchmark on your data.
-->

---
layout: two-cols
layoutClass: gap-8
---

# Oversampling + rescoring

Score cheaply, then fix the ordering with the originals.

<div class="flow my-4">
  <div class="node flex-1">Quantized copy<small>RAM, fast scoring</small><b>10 × 4 = 40</b></div><carbon:arrow-right class="arrow" />
  <div class="node red flex-1">Originals<small>disk / page cache</small><b>rescore 40</b></div><carbon:arrow-right class="arrow" />
  <div class="node db flex-1">Top 10</div>
</div>

```python
client.query_points("docs", query=vec, using="dense",
    limit=10,
    search_params=models.SearchParams(
        quantization=models.QuantizationSearchParams(
            rescore=True,
            oversampling=4.0,
        )))
```

::right::

<div class="mt-2 space-y-3 text-sm">

<div v-click class="card">
<h3>Both are query-time knobs</h3>
Change <code>oversampling</code> per request without touching the collection. Binary needs more (3 to 4×) than scalar.
</div>

<div v-click class="card">
<h3>Asymmetric quantization</h3>
Store documents in binary, but encode the <b>query</b> at higher precision. Better recall, same storage.

```json
"binary": {
  "encoding": "one_bit",
  "query_encoding": "scalar8bits"
}
```
</div>

<div v-click class="card red">
<h3>Know where rescoring reads from</h3>
If originals are on disk and not cached, each rescore is a disk read. Oversampling × limit = IOPS.
</div>

</div>

<!--
Here is how quantization keeps quality. Stage one scores candidates using the compressed vectors in RAM, but fetches more than you asked for: limit times the oversampling factor. Stage two reads those candidates' original vectors and rescores them exactly.

The code: limit 10, oversampling 4, so 40 candidates are rescored.

[click] These are query parameters, so you can tune them live. Binary usually needs three to four times oversampling, scalar needs much less.

[click] Asymmetric quantization: documents are stored in binary, but the query is encoded with eight or four bits. The query is one vector, so higher precision costs nothing in storage and improves the similarity estimate.

[click] And the operational warning: rescoring reads originals. If those are on disk and not in page cache, each candidate is a disk read. Oversampling times limit is your IOPS per query. Fast NVMe matters.
-->

---

# Memory tiers <span class="pill red">1.19</span>

One `memory` setting per structure replaces the old `on_disk` and `always_ram` flags.

<div class="grid grid-cols-3 gap-4 mt-4">
  <div class="card"><span class="pill">pinned</span><br/>Always in RAM. Must fit.</div>
  <div class="card"><span class="pill">cached</span><br/>Loaded into the OS page cache at startup. Kernel may evict.</div>
  <div class="card"><span class="pill">cold</span><br/>Lazy from disk. First touch waits for I/O.</div>
</div>

<div class="grid grid-cols-[1.2fr_1fr] gap-6 mt-5">

```python
client.create_collection(
    "docs",
    vectors_config=models.VectorParams(
        size=768, distance=models.Distance.COSINE,
        datatype=models.Datatype.FLOAT16,
        memory=models.Memory.COLD,       # originals on disk
    ),
    quantization_config=models.BinaryQuantization(
        binary=models.BinaryQuantizationConfig(
            memory=models.Memory.PINNED, # small copy in RAM
        )),
    hnsw_config=models.HnswConfigDiff(
        memory=models.Memory.CACHED),    # graph in page cache
)
```

<div class="text-sm space-y-3">

<div v-click class="card">
<h3>The billion-scale recipe</h3>
Originals <b>cold</b>, quantized <b>pinned</b>, graph <b>cached</b>. RAM holds only what the first pass touches.
</div>

<div v-click class="card red">
<h3>Gotchas</h3>
Only the quantized copy can be pinned. Set both placements explicitly: the quantized copy defaults to following the originals. Sparse indexes default to <b>pinned</b>, so budget for them in hybrid setups.
</div>

</div>

</div>

<!--
In 1.19 Qdrant unified memory placement. Every structure, vectors, graph, quantized copy, payload, sparse index, gets a memory setting with three values.

Pinned: always in RAM. Cached: preloaded into the page cache, but the kernel can evict it. Cold: read lazily from disk.

The code shows the recipe for big collections. Originals stored as float16, cold. The binary quantized copy pinned in RAM. The graph cached.

[click] The result: RAM holds the quantized vectors and the hot part of the graph, which is exactly what the first pass touches. Originals are only read for the few candidates you rescore.

[click] Three gotchas. Only the quantized copy can be pinned. If you set originals to cold and forget the quantized copy, it follows them to cold, and your first pass becomes disk-bound. And sparse indexes default to pinned, so in hybrid setups they compete for the same RAM.
-->

---
layout: section
---

<div class="kicker">Part 4</div>

# Hybrid and multi-stage queries

<p class="opacity-70">Combining retrievers inside one request</p>

<!--
Part four is the heart of the talk: combining several retrievers and rerankers in one Query API call.
-->

---

# Why one retriever is not enough

<div class="grid grid-cols-2 gap-6 mt-4">

<div class="card">
<h3>Query: <code>"error E1047 on X200 printer"</code></h3>

| Rank | Dense | BM25 |
| :-: | :-- | :-- |
| 1 | Printer troubleshooting overview | **E1047: paper feed sensor** |
| 2 | Common error codes explained | X200 spec sheet |
| 3 | Fixing paper jams | **E1047 firmware note** |

<p class="text-sm opacity-80 mt-2">Dense understands "printer problems". It does not know <b>E1047</b> is special.</p>
</div>

<div class="card red">
<h3>Query: <code>"my prints come out blank"</code></h3>

| Rank | Dense | BM25 |
| :-: | :-- | :-- |
| 1 | **Empty pages: ink and nozzles** | Print queue stays blank |
| 2 | **Faded or missing output** | Blank page in Word |
| 3 | Cleaning the print head | Blank lines in reports |

<p class="text-sm opacity-80 mt-2">BM25 matches the word "blank". Dense matches the <b>meaning</b>.</p>
</div>

</div>

<div v-click class="takeaway mt-6">
Dense covers paraphrase, sparse covers identifiers, names, and rare terms. Hybrid is usually the single biggest quality win in a pipeline.
</div>

<!--
Why hybrid? Two examples from a support corpus.

On the left, a query with an error code. The dense model knows this is a printer problem and returns generic troubleshooting pages. It has no idea E1047 is a specific code. BM25 matches the code exactly.

On the right, a natural-language query. BM25 latches onto the word "blank" and returns irrelevant pages. The dense model understands the meaning.

[click] Each retriever fails where the other succeeds. In most evaluations I have seen, adding a sparse retriever to dense is the largest single quality improvement you can make, larger than switching embedding models.
-->

---

# Sparse retrievers

All live in a `sparse_vectors_config` field and use an inverted index.

<div grid="~ cols-3 gap-4" class="mt-6">

<div v-click class="card">
<h3>BM25</h3>
<span class="pill">Modifier.IDF</span> <span class="pill">Qdrant/bm25</span>
<p class="text-sm mt-2 opacity-80">Classic term weighting. No training, no GPU, very robust baseline. Qdrant computes IDF from the live collection.</p>
</div>

<div v-click class="card">
<h3>SPLADE</h3>
<span class="pill">learned</span>
<p class="text-sm mt-2 opacity-80">A model predicts term weights and expands the vocabulary ("car" also activates "vehicle"). Stronger, but a transformer at query time.</p>
</div>

<div v-click class="card">
<h3>miniCOIL</h3>
<span class="pill">learned</span> <span class="pill">IDF</span>
<p class="text-sm mt-2 opacity-80">BM25 structure with contextual term meaning ("bank" of a river vs. a bank). Light model, keeps exact-match behavior.</p>
</div>

</div>

<div v-click class="mt-8 grid grid-cols-2 gap-6 items-center">

```python
sparse_vectors_config={
    "bm25": models.SparseVectorParams(
        modifier=models.Modifier.IDF,
        index=models.SparseIndexParams(
            memory=models.Memory.CACHED),
    ),
}
```

<div class="takeaway">
Start with server-side BM25. Move to a learned sparse model only when your eval shows the sparse leg is the weak one.
</div>

</div>

<!--
Sparse options, roughly in order of complexity.

[click] BM25. No model, no GPU, and surprisingly hard to beat on keyword-heavy data. With the IDF modifier, Qdrant computes document frequencies from the actual collection, so they stay correct as data changes.

[click] SPLADE. A transformer predicts term weights and adds related terms. Stronger, but now you run a model per query.

[click] miniCOIL. Keeps the BM25 shape but gives each term a small contextual meaning, so "bank" of a river and a bank account differ.

[click] Configuration is a sparse vector with the IDF modifier. Note the index memory: sparse indexes default to pinned, here I set them to cached.

My advice: start with BM25. Upgrade only when your eval says the sparse side is what is failing.
-->

---

# The Query API is a tree

`prefetch` produces candidates. `query` scores them. Prefetches can nest.

<div class="grid grid-cols-[1.1fr_1fr] gap-6 mt-2">

<div class="flex gap-3 mt-2">
  <div class="flex flex-col justify-between items-center text-[10px] text-violet-300 w-14 text-center">
    <span>wide<br/>cheap</span>
    <div class="flex-1 w-1 my-2 rounded" style="background: linear-gradient(#8547ff, #dc244c)"></div>
    <span class="text-pink-300">narrow<br/>expensive</span>
  </div>
  <div class="flow col flex-1">
    <div class="flex gap-3 w-full">
      <div class="node flex-1">prefetch: dense<small>binary quantized, limit 100</small></div>
      <div class="node flex-1">prefetch: bm25<small>limit 100</small></div>
    </div>
    <carbon:arrow-down class="arrow" />
    <div class="node w-3/4">fuse: RRF<small>limit 50</small></div>
    <carbon:arrow-down class="arrow" />
    <div class="node red w-3/4">query: ColBERT MaxSim<small>limit 20</small></div>
    <carbon:arrow-down class="arrow" />
    <div class="node red w-3/4">query: formula boost<small>limit 10</small></div>
    <carbon:arrow-down class="arrow" />
    <div class="node db w-1/2">client</div>
  </div>
</div>

<div class="space-y-3 text-sm mt-4">

<div v-click class="card">
<h3>Executes inside Qdrant</h3>
One request, one network round trip. No candidate lists shipped back and forth.
</div>

<div v-click class="card">
<h3>Each node has its own knobs</h3>
<code>using</code>, <code>limit</code>, <code>filter</code>, and <code>params</code> (hnsw_ef, quantization) per prefetch.
</div>

<div v-click class="card red">
<h3>Limits shrink toward the client</h3>
Wide and cheap at the leaves, narrow and expensive near the client. That is the whole performance model.
</div>

</div>

</div>

<!--
The Query API is the mental model that ties everything together. Think of a query as a tree.

The leaves at the top are prefetches: each one retrieves candidates using one vector. Inner nodes rescore or fuse their children's candidates. The root returns results.

In this tree: dense and BM25 each fetch 100 candidates, RRF fuses them to 50, ColBERT reranks to 20, and a formula boost produces the final 10.

[click] It runs entirely inside Qdrant. One round trip.

[click] Every node can have its own filter, its own limit, its own search params, so a quantized coarse pass and an exact rescoring pass can coexist.

[click] The performance rule: cheap operations on many candidates at the leaves, expensive operations on few candidates near the client. Get that shape right and the rest is tuning.
-->

---

# Fusion: RRF and DBSF

<div class="grid grid-cols-[1fr_1.15fr] gap-6">

<div>

### Reciprocal Rank Fusion

$$
\text{RRF}(d) = \sum_{i} \frac{w_i}{k + \text{rank}_i(d)}
$$

<div class="text-sm opacity-80 mt-2">

- Uses **ranks**, ignores raw scores, so dense and BM25 scales do not matter
- Qdrant default `k = 2` (the classic paper uses 60): rewards the top ranks more
- `weights` let you trust one leg more

</div>

### Distribution-Based Score Fusion

<div class="text-sm opacity-80">

Normalizes each leg's scores by their distribution, then sums. Keeps score magnitude, which RRF throws away. No parameters.

</div>

</div>

<div>

```python {*|3-10|11-13|*}
hits = client.query_points(
    "docs",
    prefetch=[
        models.Prefetch(
            query=dense_vec, using="dense", limit=100),
        models.Prefetch(
            query=models.Document(
                text=q, model="Qdrant/bm25"),
            using="bm25", limit=100),
    ],
    query=models.RrfQuery(
        rrf=models.Rrf(k=2, weights=[1.0, 0.7])),
    limit=10,
).points
```

```python
# alternative: score-aware fusion
query=models.FusionQuery(fusion=models.Fusion.DBSF)
```

<div v-click class="takeaway mt-3 text-sm">
Prefetch limits matter more than <code>k</code>: a document ranked 150th by BM25 cannot be fused if the leg stops at 100.
</div>

</div>

</div>

<!--
Once you have two candidate lists, you need to merge them.

Reciprocal rank fusion only looks at ranks. Each document gets weight over k plus rank, summed over the lists it appears in. Because it ignores raw scores, you never need to normalize cosine similarities against BM25 scores.

Qdrant's default k is 2, which strongly rewards documents at the very top of a list. Classic literature uses 60, which flattens things. Since 1.17 you can set k and per-leg weights.

DBSF is the alternative: it normalizes each leg's scores using their distribution and sums them, so a document that is far more similar than the rest keeps that advantage.

[click] In code: two prefetches with their own limits.

[click] Then the fusion query with k and weights. Here I trust BM25 a little less.

[click] The parameter people forget is the prefetch limit. A document that a leg does not return cannot be fused. Raising prefetch limits often helps more than tuning k.
-->

---

# A multi-stage pipeline, step by step

````md magic-move {lines: true}
```python
# Stage 1: one cheap retriever
client.query_points(
    "docs",
    query=dense_vec, using="dense",
    limit=10,
)
```

```python
# Stage 2: wide, cheap pass on quantized vectors; exact rescore on top
client.query_points(
    "docs",
    prefetch=models.Prefetch(
        query=dense_vec, using="dense", limit=200,
        params=models.SearchParams(
            quantization=models.QuantizationSearchParams(rescore=False))),
    query=dense_vec, using="dense",   # rescore 200 with full precision
    limit=10,
)
```

```python
# Stage 3: hybrid leaves, fused, then exact rescore
client.query_points(
    "docs",
    prefetch=models.Prefetch(
        prefetch=[
            models.Prefetch(query=dense_vec, using="dense", limit=200,
                params=models.SearchParams(
                    quantization=models.QuantizationSearchParams(rescore=False))),
            models.Prefetch(query=models.Document(text=q, model="Qdrant/bm25"),
                using="bm25", limit=200),
        ],
        query=models.RrfQuery(rrf=models.Rrf()),
        limit=50,
    ),
    query=colbert_vecs, using="colbert",   # MaxSim late interaction
    limit=10,
)
```

```python
# Stage 4: same tree, with tenant filter applied once at every leaf
client.query_points(
    "docs",
    prefetch=models.Prefetch(
        prefetch=[
            models.Prefetch(query=dense_vec, using="dense", limit=200,
                params=models.SearchParams(
                    quantization=models.QuantizationSearchParams(rescore=False))),
            models.Prefetch(query=models.Document(text=q, model="Qdrant/bm25"),
                using="bm25", limit=200),
        ],
        query=models.RrfQuery(rrf=models.Rrf()),
        limit=50,
    ),
    query=colbert_vecs, using="colbert",
    query_filter=models.Filter(must=[
        models.FieldCondition(key="tenant", match=models.MatchValue(value="acme"))]),
    limit=10,
)
```
````

<!--
Let's build the tree from the previous slide in code, one step at a time.

Stage one is what most tutorials stop at: one dense search.

[click] Stage two: a wide first pass of 200 candidates on the quantized vectors without rescoring, then the outer query rescores those 200 with full-precision vectors. That is oversampling, made explicit.

[click] Stage three: two leaves, dense and BM25, fused with RRF down to 50, and then ColBERT late interaction reranks those 50. Notice ColBERT only ever sees 50 points, which is why it can live without an HNSW graph.

[click] Stage four: add a filter. The top-level filter propagates to the prefetches, so every leaf only considers this tenant's points.

This is one request, one round trip, and it is a production-grade retrieval pipeline.
-->

---
layout: two-cols
layoutClass: gap-8
---

# Late interaction (ColBERT, ColPali)

Keep **one vector per token**. Score with MaxSim:

$$
s(q, d) = \sum_{i \in q} \max_{j \in d} \; q_i \cdot d_j
$$

<v-clicks>

- Captures word-level matches a single vector averages away
- **ColPali / ColQwen** do the same on page images: no OCR
- Storage: a 300-token chunk is **300 × 128 dims** instead of 1 × 768

</v-clicks>

<div v-click class="takeaway mt-5">
Use it as a reranker over a small candidate set, never as the first stage.
</div>

::right::

<div class="mt-12">

### Cost per chunk (float32)

| Representation | Vectors | Bytes |
| :-- | :-: | --: |
| dense 768 | 1 | 3 KB |
| ColBERT 128 | ~300 | ~150 KB |
| ColPali page 128 | ~1,030 | ~520 KB |

<div v-click class="card mt-6 text-sm">
<h3>Make it affordable</h3>

- `hnsw_config m=0`: no graph for token vectors
- `memory: cold`: read only for the reranked few
- smaller storage, e.g. `turbo4` multivectors, or pooled ColPali rows for a first pass

</div>

</div>

<!--
Late interaction models keep a vector per token. The score is MaxSim: for each query token, find the best-matching document token, and sum.

[click] This captures fine-grained matches that a single pooled vector averages away.

[click] ColPali and ColQwen apply the same idea to page images, which lets you search PDFs without OCR.

[click] The cost is storage. A 300-token chunk becomes 300 vectors. On the right: about 150 kilobytes per chunk versus 3 for a dense vector. Fifty times more.

[click] So you use it only as a reranker over 50 to 100 candidates.

[click] And you make it cheap: m equal zero so there is no graph, cold memory so the vectors live on disk and are only read for the few candidates you rerank, and compact datatypes.
-->

---

# The Matryoshka trick

Many models (OpenAI `text-embedding-3`, Nomic, Jina, bge-m3 variants) put the most information in the first dimensions.

<div class="grid grid-cols-[1.2fr_1fr] gap-6 mt-4">

```python
full = embed(text)                  # 1536 dims
small = normalize(full[:256])       # truncated prefix

client.upsert("docs", points=[models.PointStruct(
    id=i, payload=payload,
    vector={"small": small, "full": full},
)])

client.query_points(
    "docs",
    prefetch=models.Prefetch(
        query=q_small, using="small", limit=200),
    query=q_full, using="full",     # rescore 200
    limit=10,
)
```

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>Small vector gets the graph</h3>
256 dims: 6× less RAM for the HNSW pass, faster distance math.
</div>

<div v-click class="card">
<h3>Full vector only rescores</h3>
Set its memory to <code>cold</code> and its <code>m</code> to 0. Read 200 of them per query.
</div>

<div v-click class="card red">
<h3>Same shape as quantization</h3>
Cheap approximation first, exact score last. Combine both for the cheapest first pass.
</div>

</div>

</div>

<!--
Another variation on the same theme. Matryoshka-trained models put most of the information in the first dimensions, so you can truncate the vector and it still works.

Store two named vectors: a truncated 256-dimension version and the full one.

[click] The small vector gets the HNSW graph. Six times less memory for the first pass.

[click] The full vector is only used to rescore 200 candidates, so it can be cold and graph-less.

[click] Notice this is the same pattern as quantization: approximate first, exact last. You can stack them: binary-quantized 256-dimension prefix as the first pass, full vectors to rescore.
-->

---
layout: section
---

<div class="kicker">Part 5</div>

# Relevance shaping

<p class="opacity-70">Business logic on top of similarity</p>

<!--
Part five. Similarity is not the only thing users care about. Freshness, popularity, and variety matter too.
-->

---

# Score boosting with formulas

<div class="grid grid-cols-[1.25fr_1fr] gap-6">

<div style="--slidev-code-font-size: 11px; --slidev-code-line-height: 17px;">

```python {*|9|12-13|3-6,14|15-16|18}
from qdrant_client import models as m

fresh = m.ExpDecayExpression(exp_decay=m.DecayParamsExpression(
    x=m.DatetimeKeyExpression(datetime_key="updated_at"),
    target=m.DatetimeExpression(datetime="2026-12-14T00:00:00Z"),
    scale=30 * 86400, midpoint=0.5))  # half weight at 30 days

client.query_points("docs",
    prefetch=hybrid_prefetch,  # e.g. the RRF tree, limit 100
    query=m.FormulaQuery(
        formula=m.SumExpression(sum=[
            "$score",
            m.MultExpression(mult=[0.3, "popularity"]),
            m.MultExpression(mult=[0.2, fresh]),
            m.MultExpression(mult=[0.1, m.FieldCondition(
                key="section", match=m.MatchAny(any=["FAQ", "Guide"]))]),
        ]),
        defaults={"popularity": 0.0}),
    limit=10)
```

</div>

<div class="space-y-3 text-sm">

<div class="card">
<h3>Building blocks</h3>
<code>$score</code>, <code>$score[i]</code> per prefetch, payload keys, conditions (1 or 0), <code>sum</code>, <code>mult</code>, <code>div</code>, <code>pow</code>, <code>ln</code>, <code>max</code>/<code>min</code>, geo distance, linear / exp / gauss decay.
</div>

<div v-click class="card red">
<h3>Mind the scales</h3>
RRF scores are small (≤ 1). A raw popularity count of 5,000 will swamp them. Normalize or cap each term.
</div>

<div v-click class="card">
<h3>Runs on candidates only</h3>
Formulas rescore what prefetch returned. They cannot surface a document retrieval missed.
</div>

</div>

</div>

<!--
Score boosting lets you express ranking logic as a formula over the prefetch score and payload values, evaluated inside Qdrant.

[click] It sits on top of a prefetch, usually the hybrid tree.

[click] Start with the retrieval score, add a weighted popularity field.

[click] Add a freshness term: exponential decay on the updated_at datetime. With a 30-day scale and a midpoint of 0.5, a 30-day-old document gets half the freshness bonus.

[click] And a condition: one if the section is a FAQ or guide, else zero.

Defaults handle documents without a popularity field.

[click] The most common bug: scale mismatch. RRF scores are tiny. If you add a raw view count, it dominates everything. Normalize each term.

[click] And remember formulas rescore candidates. If retrieval did not find a document, no boost can bring it back. That is why prefetch limits are generous.
-->

---

# Diversity: MMR and grouping

Top-10 results that are 8 chunks of the same page waste the LLM's context.

<div class="grid grid-cols-2 gap-6 mt-4">

<div>

### Maximal Marginal Relevance <span class="pill">1.17</span>

```python
client.query_points(
    "docs",
    query=models.NearestQuery(
        nearest=dense_vec,
        mmr=models.Mmr(
            diversity=0.5,         # 0 relevance, 1 diversity
            candidates_limit=100,
        )),
    using="dense",
    limit=10,
)
```

<p class="text-sm opacity-80">Picks one result at a time, penalizing similarity to those already chosen. Output order is selection order.</p>

</div>

<div>

### Group by document

```python
res = client.query_points_groups(
    "docs",
    query=dense_vec, using="dense",
    group_by="doc_id",
    limit=5,         # 5 distinct documents
    group_size=2,    # best 2 chunks each
)
for g in res.groups:
    print(g.id, [h.id for h in g.hits])
```

<p class="text-sm opacity-80">Hard guarantee: at most <code>group_size</code> chunks per document. Pair with a lookup collection to fetch the parent once.</p>

</div>

</div>

<!--
A classic RAG failure: the top ten chunks all come from the same document, often adjacent chunks saying the same thing. You fill the context window with redundancy.

Two tools. MMR, available since 1.17: Qdrant fetches 100 candidates and picks results one at a time, each time penalizing candidates that are similar to what it already picked. Diversity zero is pure relevance, one is pure diversity. Half is a good start.

Grouping is a hard constraint: group by document ID, return five distinct documents with at most two chunks each. You can also attach a lookup collection to fetch each parent document once per group.

MMR is soft and semantic. Grouping is hard and structural. Use grouping when you have a clear document ID, MMR when redundancy crosses documents.
-->

---

# When is a cross-encoder worth it?

A cross-encoder reads query and document **together**. Most accurate, slowest.

<div class="grid grid-cols-[1fr_1fr] gap-8 mt-6">

<div>

| Reranker | Runs in | Cost per 50 docs |
| :-- | :-- | :-- |
| RRF / DBSF | Qdrant | ~free |
| ColBERT MaxSim | Qdrant | low |
| Cross-encoder | your service / API | 50 model passes |
| LLM judge | API | highest |

</div>

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>Worth it when</h3>
Your eval shows the right document is in the top 50 but not the top 5. That is a <b>ranking</b> problem.
</div>

<div v-click class="card red">
<h3>Not worth it when</h3>
The right document is not in the top 50 at all. That is a <b>recall</b> problem: fix chunking, hybrid, or prefetch limits.
</div>

<div v-click class="card">
<h3>Keep it bounded</h3>
Rerank 20 to 50 candidates, batch them, set a timeout, and fall back to the fused order.
</div>

</div>

</div>

<!--
Cross-encoders are the most accurate rerankers because they read query and document together. They are also the slowest, because they run a model forward pass per candidate, and they run outside Qdrant.

[click] Here is the decision rule. Look at your eval. If the right document is in the top 50 but not the top 5, ranking is your problem, and a cross-encoder helps.

[click] If the right document is not in the top 50 at all, a reranker cannot fix it. You have a recall problem.

[click] And if you add one, bound it: a fixed candidate count, batched calls, a timeout, and a fallback to the fused order so one slow model call does not become your p99.
-->

---
layout: section
---

<div class="kicker">Part 6</div>

# Measure and operate

<p class="opacity-70">You cannot tune what you do not measure</p>

<!--
Part six. Everything so far is a hypothesis until you measure it.
-->

---

# Evaluate the pipeline, not the vibe

<div class="grid grid-cols-[1fr_1.2fr] gap-6">

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>1. Golden set</h3>
100 to 500 real queries with labeled relevant chunks. Mine search logs, add hard cases (IDs, typos, negations).
</div>

<div v-click class="card">
<h3>2. Two separate questions</h3>
<b>Index recall</b>: ANN vs. <code>exact=True</code>. Tunes HNSW and quantization.<br/>
<b>Retrieval quality</b>: results vs. labels. Tunes chunking, models, fusion.
</div>

<div v-click class="card red">
<h3>3. One change at a time</h3>
Track recall@k, nDCG@10, MRR, and p99 per configuration.
</div>

</div>

<div v-click="2">

```python
from ranx import Qrels, Run, evaluate

qrels = Qrels(labels)     # {qid: {doc_id: relevance}}

def run_pipeline(search) -> Run:
    return Run({
        qid: {str(p.id): p.score for p in search(q)}
        for qid, q in queries.items()
    })

for name, search in configs.items():
    print(name, evaluate(qrels, run_pipeline(search),
          ["recall@10", "ndcg@10", "mrr"]))
```

<div class="text-xs opacity-70 mt-2">
<code>configs</code> maps names like <code>dense</code>, <code>hybrid_rrf</code>, <code>hybrid_colbert</code> to search functions.
</div>

</div>

</div>

<!--
Evaluation is where most pipelines are weakest.

[click] First, build a golden set. A few hundred real queries with labeled relevant chunks. Pull them from search logs, and deliberately add the hard cases: error codes, typos, negation.

[click] Second, separate two questions. Index recall compares ANN to exact search; it tells you whether HNSW and quantization are losing results. Retrieval quality compares results to human labels; it tells you whether your chunking, models, and fusion are right. Mixing them up leads to tuning the wrong knob.

[click] Third, change one thing at a time, and record quality and latency together.

The code uses ranx: define each pipeline variant as a function, run the golden set through it, and compare recall, nDCG, and MRR side by side.
-->

---

# The latency budget

<div class="grid grid-cols-[1.2fr_1fr] gap-8 mt-2">

<div>

| Stage | Typical | Lever |
| :-- | --: | :-- |
| Query embedding (API) | 30 to 150 ms | local / smaller model, cache |
| Network to Qdrant | 1 to 5 ms | same region, gRPC, keep-alive |
| Hybrid prefetch + fuse | 2 to 20 ms | quantization, `hnsw_ef`, limits |
| ColBERT rerank (50) | 5 to 20 ms | fewer candidates, RAM placement |
| Cross-encoder (50) | 50 to 300 ms | batch, timeout, smaller model |

<div v-click class="takeaway mt-4">
Profile first. The vector search is often the <b>smallest</b> number on this table.
</div>

</div>

<div class="space-y-3 text-sm">

<div v-click class="card">

```python
client = QdrantClient(url=URL, prefer_grpc=True)
```
Binary protocol, less serialization for big vectors.

</div>

<div v-click class="card">

```python
client.query_batch_points("docs", requests=[
    models.QueryRequest(query=v, using="dense", limit=10)
    for v in vectors])
```
Many queries, one round trip.

</div>

<div v-click class="card red">
Warm up after deploys: <code>cached</code> structures load at startup, <code>cold</code> ones pay on first touch.
</div>

</div>

</div>

<!--
Where does the time go? These are ballpark ranges, so measure your own.

Query embedding through an external API is often the largest item. Network to Qdrant is small if you are in the same region. The Qdrant part, even with hybrid fusion, is typically single-digit to tens of milliseconds. Cross-encoders can be the biggest of all.

[click] So profile before optimizing. Teams often spend a week tuning HNSW to save 3 milliseconds while the embedding call takes 120.

[click] Practical levers: gRPC, which is cheaper to serialize for large vectors.

[click] Batch queries when you have several, for example query expansion or multiple sub-questions.

[click] And warm up after deploys, because cold structures load on first access, which shows up as a latency spike.
-->

---

# Scaling out: segments, shards, replicas

<div grid="~ cols-3 gap-4" class="mt-4">

<div v-click class="card">
<h3>Segments</h3>
<p class="text-sm opacity-80">A shard is split into segments searched in parallel.</p>

```json
// latency: 1 segment per core
"optimizers_config": {
  "default_segment_number": 16
}
```

```json
// throughput: few big segments
"optimizers_config": {
  "default_segment_number": 2,
  "max_segment_size": 5000000
}
```

</div>

<div v-click class="card">
<h3>Shards</h3>
<p class="text-sm opacity-80">Split data across nodes. More shards: more parallelism and more total RAM.</p>

```python
client.create_collection("docs",
    vectors_config=vc,
    shard_number=6,
    replication_factor=2)
```

<p class="text-xs opacity-70 mt-2">Pick a shard count with room to grow; resharding exists but is an operation.</p>

</div>

<div v-click class="card red">
<h3>Replicas</h3>
<p class="text-sm opacity-80">Copies of shards. More replicas: more read throughput and fault tolerance.</p>

<p class="text-sm opacity-80 mt-3">1.19 adds <b>read affinity</b> (<code>X-Qdrant-Route-Affinity</code>) so one session reads from one replica consistently.</p>

<p class="text-sm opacity-80 mt-3">1.19 also adds <b>resource quotas</b> to stop nodes from running out of RAM or disk.</p>

</div>

</div>

<!--
Three levels of parallelism.

[click] Segments, inside a shard. Many segments let one query use many cores, which lowers latency. Few big segments do less total work per query, which raises throughput. Pick based on whether you are latency-bound or throughput-bound.

[click] Shards spread data across nodes. Choose a count with headroom: Qdrant supports resharding, but it is an operation you would rather plan than do in a hurry.

[click] Replicas copy shards for read throughput and availability. In 1.19, read affinity lets a session stick to one replica so a user does not see results jump between slightly different replicas, and resource quotas protect nodes from out-of-memory conditions.
-->

---

# Recipes

<div class="text-sm">

| | Low latency | Low memory | Max recall |
| :-- | :-- | :-- | :-- |
| **Originals** | `float16`, `cached` | `float16` or `turbo8`, `cold` | `float32`, `cached` |
| **Quantization** | scalar int8, `pinned` | binary 1 to 2 bit, `pinned` | scalar int8 or none |
| **Rescore** | `oversampling` 1.5 | `oversampling` 3 to 4 | `oversampling` 2 + ColBERT |
| **HNSW** | `m` 16, `hnsw_ef` 64 | `m` 8 to 12, `cached` | `m` 32, `ef_construct` 256, `hnsw_ef` 256 |
| **Segments** | one per core | default | default |
| **Hybrid** | dense + BM25, RRF | dense + BM25, RRF | dense + BM25 + RRF + ColBERT |
| **Extras** | gRPC, batch | Matryoshka prefix for first pass | cross-encoder on top 30 |

</div>

<div v-click class="takeaway mt-6">
Start from the column closest to your constraint, then let the golden set and p99 dashboards move you.
</div>

<!--
Here is the cheat sheet. Three profiles.

Low latency: everything the first pass touches is in RAM, modest oversampling, one segment per core, gRPC.

Low memory: originals cold on disk, binary quantization pinned, higher oversampling to compensate, smaller m, and a Matryoshka prefix if your model supports it.

Max recall: full precision, a denser graph with higher ef, hybrid fusion, ColBERT rerank, and a cross-encoder on a small set.

[click] These are starting points, not answers. Pick the column that matches your hardest constraint, then let your evaluation set and latency dashboards move you.
-->

---

# Reference architecture

<div class="grid grid-cols-[1fr_auto_1fr_auto_1fr_auto_auto] gap-2 items-center mt-2">

<div class="lane h-full">
  <div class="lane-title">Ingest</div>
  <div class="flow col">
    <div class="node w-full">Docs</div><carbon:arrow-down class="arrow" />
    <div class="node w-full">Structure-aware chunking</div><carbon:arrow-down class="arrow" />
    <div class="node w-full">Embed<small>dense, BM25, ColBERT</small></div><carbon:arrow-down class="arrow" />
    <div class="node w-full">upload_points<small>parallel, indexing deferred</small></div>
  </div>
</div>
<carbon:arrow-right class="arrow" />
<div class="lane h-full" style="border-color: rgba(220,36,76,0.45)">
  <div class="lane-title">Qdrant collection</div>
  <div class="flow col">
    <div class="node db w-full">dense<small>binary pinned, originals cold</small></div>
    <div class="node db w-full">bm25<small>IDF, index cached</small></div>
    <div class="node db w-full">colbert<small>m=0, cold</small></div>
    <div class="node w-full">payload indexes<small>tenant, updated_at, doc_id</small></div>
  </div>
</div>
<carbon:arrow-right class="arrow" />
<div class="lane h-full">
  <div class="lane-title">One Query API request</div>
  <div class="flow col">
    <div class="node w-full">prefetch<small>dense + bm25</small></div><carbon:arrow-down class="arrow" />
    <div class="node w-full">RRF fuse</div><carbon:arrow-down class="arrow" />
    <div class="node red w-full">ColBERT MaxSim</div><carbon:arrow-down class="arrow" />
    <div class="node red w-full">formula boost / group</div>
  </div>
</div>
<carbon:arrow-right class="arrow" />
<div class="node db">LLM</div>

</div>

<div class="node red mt-4 flex items-center justify-center gap-2">
  <carbon:renew /> Eval loop: golden set, recall@10, nDCG, p99. Feeds back into chunking, models, and fusion.
</div>

<!--
Putting it all together.

Ingestion: structure-aware chunking, three embeddings per chunk, parallel upload with indexing deferred.

The collection: dense vectors with a pinned binary copy and cold originals, BM25 with IDF, ColBERT without a graph, and payload indexes on every field we filter or group by.

The query: a single request with hybrid prefetch, RRF, ColBERT rerank, and a formula or grouping step.

And the dotted line is the most important arrow: evaluation feeds back into the first stage. When quality drops, the fix is often in chunking, not in the index.
-->

---
layout: center
class: text-center
---

<style scoped>
.slidev-layout {
  background-image: linear-gradient(rgba(9, 14, 26, 0.55), rgba(9, 14, 26, 0.75)), url(/orbit.png);
  background-size: cover;
  background-position: center;
}
</style>

# Thank you!

<div class="mt-6 text-lg opacity-90">Retrieval is a pipeline. Measure every stage.</div>

<div class="mt-10 grid grid-cols-3 gap-6 text-sm max-w-3xl mx-auto">
  <a href="https://qdrant.tech/documentation/search/hybrid-queries/" target="_blank" class="card hover:opacity-90">
    <div class="font-bold text-pink-300">Hybrid queries</div>
    <div class="opacity-70 text-xs">Query API, prefetch, fusion</div>
  </a>
  <a href="https://qdrant.tech/documentation/manage-data/quantization/" target="_blank" class="card hover:opacity-90">
    <div class="font-bold text-violet-300">Quantization</div>
    <div class="opacity-70 text-xs">scalar, binary, TurboQuant</div>
  </a>
  <a href="https://qdrant.tech/documentation/ops-configuration/memory-tiers/" target="_blank" class="card hover:opacity-90">
    <div class="font-bold text-pink-300">Memory tiers</div>
    <div class="opacity-70 text-xs">pinned, cached, cold</div>
  </a>
  <a href="https://qdrant.tech/documentation/manage-data/multitenancy/" target="_blank" class="card hover:opacity-90">
    <div class="font-bold text-violet-300">Multitenancy</div>
    <div class="opacity-70 text-xs">is_tenant, payload_m</div>
  </a>
  <a href="https://qdrant.tech/documentation/search/search-relevance/" target="_blank" class="card hover:opacity-90">
    <div class="font-bold text-pink-300">Search relevance</div>
    <div class="opacity-70 text-xs">formulas, decay, MMR</div>
  </a>
  <a href="https://qdrant.tech/benchmarks/" target="_blank" class="card hover:opacity-90">
    <div class="font-bold text-violet-300">Benchmarks</div>
    <div class="opacity-70 text-xs">methodology and results</div>
  </a>
</div>

<!--
To summarize: retrieval is a pipeline, not a single search call. Chunking sets the ceiling, hybrid search raises recall, quantization and memory tiers control cost, multi-stage queries buy back precision, and evaluation tells you which of those to touch next.

The links here cover each part in depth. Thank you, and I am happy to take questions.
-->
