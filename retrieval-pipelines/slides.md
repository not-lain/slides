---
theme: seriph
colorSchema: dark
background: /orbit.png
title: Designing High-Performance Retrieval Pipelines Using Qdrant
info: |
  ## Designing High-Performance Retrieval Pipelines Using Qdrant

  A beginner-friendly tour of how search systems find the right answer:
  embeddings, indexing, compression, hybrid search, reranking, and evaluation with Qdrant.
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

<div class="kicker mb-3">Beginner friendly</div>

<h1 class="glow !text-4xl !leading-tight" style="-webkit-text-fill-color: white; background: none;">Designing High-Performance Retrieval Pipelines Using Qdrant</h1>

</div>

<div
  v-motion
  :initial="{ y: 50, opacity: 0 }"
  :enter="{ y: 0, opacity: 1, transition: { delay: 300, duration: 800 } }"
  class="text-xl mt-6 opacity-90"
>

How a search system finds the right answer, step by step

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
Welcome everyone. Today is about retrieval: the part of a search system or an AI assistant that finds the right pieces of information before anything is shown to the user.

You do not need any background in vector databases or machine learning. We start from the basics, what an embedding is and how a computer measures "similar", and build up one step at a time.

At each step I explain the idea in plain words first, then show what it looks like in Qdrant. The code is Python, and you can run all of it with a recent Qdrant release (1.19 and later). If a slide has code, focus on the idea first; the code is there for later.
-->

---
layout: section
---

<div class="kicker">Part 0</div>

# The basics

<p class="opacity-70">Everything you need to follow the rest of the talk</p>

<!--
Before we talk about pipelines, let's build a shared vocabulary. If you already know what an embedding is, this part is a quick refresher.
-->

---

# What is retrieval?

Think of a librarian. You ask a question, they bring back the few pages that answer it.

<div class="flow mt-8">
  <div class="node flex-1">Your question<small>"How do I get a refund?"</small></div><carbon:arrow-right class="arrow" />
  <div class="node red flex-1">Retrieval<small>find the right pages</small></div><carbon:arrow-right class="arrow" />
  <div class="node flex-1">Top results<small>3 to 10 short passages</small></div><carbon:arrow-right class="arrow" />
  <div class="node db flex-1">Answer<small>shown to a user, or given to an AI</small></div>
</div>

<div grid="~ cols-2 gap-6" class="mt-8">

<div v-click class="card">
<h3>Search</h3>
A user types a query and sees a list of results, like a website search bar.
</div>

<div v-click class="card red">
<h3>RAG (Retrieval-Augmented Generation)</h3>
An AI model (an LLM, like ChatGPT) first <b>retrieves</b> relevant text, then writes an answer based on it. The AI can only be as good as the pages it was given.
</div>

</div>

<div v-click class="takeaway mt-6">
Retrieval decides what the user or the AI gets to see. If the right page is not found, nothing later can fix it.
</div>

<!--
Retrieval is the librarian step. Someone asks a question, and the system finds the handful of passages most likely to answer it.

[click] In classic search, those results go straight to a person.

[click] In RAG, which stands for retrieval-augmented generation, they go to an AI model, which reads them and writes an answer. This is how most "chat with your documents" tools work.

[click] Either way, retrieval is the gatekeeper. A great AI model given the wrong pages still gives a wrong answer.
-->

---

# What is an embedding?

An embedding model turns text into a list of numbers, called a **vector**. Texts with similar meaning get similar numbers.

<div class="grid grid-cols-[1fr_1.1fr] gap-8 mt-4 items-center">

<div>

```python
embed("How do I get a refund?")
# [0.12, -0.48, 0.33, ..., 0.07]
#  384 numbers in total

embed("Can I have my money back?")
# [0.11, -0.45, 0.35, ..., 0.09]
#  different words, very similar numbers
```

<div v-click class="takeaway mt-4 text-sm">
Think of each vector as a <b>location on a map of meaning</b>. Real embeddings have hundreds of dimensions instead of 2, but the idea is the same.
</div>

</div>

<img src="/gifs/embedding-map.gif" class="w-full rounded-lg" alt="Animation: phrases become lists of numbers and land as dots on a map of meaning; the question lands next to the money-related dots" />

</div>

<!--
This is the single most important idea of the talk.

An embedding model reads a piece of text and outputs a list of numbers, a vector. The important property: texts that mean similar things get vectors that are close together, even if they share no words. "Refund" and "money back" end up as neighbors.

[click] So picture a map, like in the animation. Every phrase goes through the embedding model, comes out as numbers, and lands as a dot. Phrases about money end up together, phrases about logging in end up together. Your question becomes a dot too, and searching means finding the dots closest to it. Real models use hundreds of dimensions, not two, but the intuition holds.
-->

---

# How close is "close"?

To compare two vectors, Qdrant computes a **similarity score**.

<div class="grid grid-cols-[1.4fr_1fr] gap-6 mt-4 items-center">

<img src="/gifs/cosine.gif" class="w-full rounded-lg" alt="Animation: a document arrow and a question arrow; as the angle between them grows, the similarity score falls from 0.95 to 0" />

<div class="space-y-3 text-sm">

<div v-click class="card">
<b>0.9 and up: very similar</b><br/>
<span class="opacity-80">"refund policy" vs "how do I get my money back"</span>
</div>

<div v-click class="card">
<b>around 0.5: loosely related</b><br/>
<span class="opacity-80">"refund policy" vs "shipping times"</span>
</div>

<div v-click class="card red">
<b>near 0: unrelated</b><br/>
<span class="opacity-80">"refund policy" vs "office parking rules"</span>
</div>

</div>

</div>

<div v-click class="mt-4 text-sm opacity-90">

**Cosine similarity** checks whether two vectors point the same way. Search is simply: <b>score the question against the documents and keep the top k</b> (the k best, for example the top 10).

</div>

<!--
How does the computer decide what is close? It computes a similarity score between two vectors. In the animation, each vector is an arrow. When the arrows point the same way, the score is close to 1. As the angle opens up, the score drops, and at a right angle it is 0.

[click] Near 1 means very similar.

[click] In the middle means loosely related.

[click] Near 0 means unrelated. (The numbers here are illustrative.)

[click] The most common measure is cosine similarity, which checks the angle between vectors. You do not need the math. What matters: search means scoring your question against stored documents and keeping the top k. When I say "top k" for the rest of the talk, I mean "the k best results".
-->

---

# What is Qdrant?

A **vector database**: it stores vectors and finds the closest ones to a query, fast.

<div class="grid grid-cols-[1fr_1.2fr] gap-8 mt-6">

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>Collection</h3>
A named group of data, like a table in a regular database. For example <code>docs</code>.
</div>

<div v-click class="card">
<h3>Point</h3>
One stored item, like a row. Usually one chunk of text.
</div>

<div v-click class="card red">
<h3>Vector + payload</h3>
Each point has a <b>vector</b> (its location on the map) and a <b>payload</b>: extra info stored as JSON, like the original text, the language, or a date.
</div>

</div>

<div v-click="1">

```python
# one point
{
  "id": 1,
  "vector": [0.12, -0.48, 0.33, ...],
  "payload": {
    "text": "Refunds are issued within 5 days.",
    "lang": "en",
    "updated_at": "2026-11-02"
  }
}
```

<p class="text-sm opacity-70">Think of the payload as a sticky note attached to each point. Later we use it to filter ("only English") and to rank ("newer first").</p>

</div>

</div>

<!--
Qdrant is a vector database. Its job is to store a lot of vectors and quickly find the ones closest to a query vector.

[click] Data lives in collections, similar to tables.

[click] Each item is a point, similar to a row. Usually one point per chunk of text.

[click] A point has a vector, which is its location on the map of meaning, and a payload, which is plain JSON with any extra information you want. The payload is how we will filter and boost results later.
-->

---

# Your first search, in 15 lines

```python {*|3|6-9|11-16|18-22|*}
from qdrant_client import QdrantClient, models

client = QdrantClient(":memory:")   # a local Qdrant for experiments
model = "BAAI/bge-small-en-v1.5"    # the embedding model

client.create_collection("docs",
    vectors_config=models.VectorParams(
        size=client.get_embedding_size(model),  # 384 numbers per vector
        distance=models.Distance.COSINE))

texts = ["Refunds are issued within 5 days.",
         "Reset your password from the login page.",
         "Our office is open 9 to 5."]
client.upsert("docs", points=[
    models.PointStruct(id=i, vector=models.Document(text=t, model=model),
                       payload={"text": t}) for i, t in enumerate(texts)])

hits = client.query_points("docs",
    query=models.Document(text="Can I get my money back?", model=model),
    limit=1).points
print(hits[0].payload["text"])
# Refunds are issued within 5 days.
```

<div class="text-sm opacity-70 mt-2">Install with <code>pip install "qdrant-client[fastembed]"</code>. The <code>Document</code> object tells the client to create the embedding for you.</div>

<!--
Here is a complete search system. You can run it on your laptop.

[click] We start a local, in-memory Qdrant. No server needed for experiments.

[click] We create a collection and tell it how long the vectors are and how to compare them: cosine similarity.

[click] We add three short texts. The Document object means "embed this text with this model", so we never handle the numbers ourselves.

[click] We search with a question that shares no words with the right answer, and it still finds the refund sentence. That is the power of embeddings.

[click] The rest of this talk is about making this simple loop accurate, fast, and affordable at a much larger scale.
-->

---

# Words we will use

<div class="grid grid-cols-2 gap-x-10 gap-y-2 text-sm mt-4">

<div><span class="pill">chunk</span> A small piece of a document, a few paragraphs long.</div>
<div><span class="pill">embedding / vector</span> The list of numbers that represents a chunk's meaning.</div>
<div><span class="pill">payload</span> Extra JSON stored with each point: text, date, language.</div>
<div><span class="pill">top k</span> The k best results, for example the top 10.</div>
<div><span class="pill">index</span> A data structure that makes search fast, like the index at the back of a book.</div>
<div><span class="pill">dense vector</span> An embedding that captures <b>meaning</b>.</div>
<div><span class="pill">sparse vector</span> A keyword-based vector that captures <b>exact words</b>.</div>
<div><span class="pill">reranking</span> Taking a shortlist and re-ordering it with a more careful method.</div>
<div><span class="pill red">latency</span> How long one search takes, in milliseconds (ms).</div>
<div><span class="pill red">recall</span> Out of the results we should have found, how many did we find?</div>
<div><span class="pill red">RAM</span> Fast, expensive computer memory. Disk is slower but cheap.</div>
<div><span class="pill red">LLM</span> Large language model, the AI that writes answers.</div>

</div>

<div class="takeaway mt-8">
If a term on a later slide is unclear, it is probably on this page. Feel free to ask at any time.
</div>

<!--
A small glossary before we go further. I will define things again as they come up, but this page is your safety net.

The red ones are the terms we use to measure a system: latency is speed, recall is "did we find what we should have", RAM is the expensive memory that most of the cost comes from.
-->

---
transition: fade-out
---

# What does "high-performance" mean?

We judge a search system on four things. Improving one usually costs a bit of another.

<div grid="~ cols-4 gap-4" class="mt-8">

<div v-click class="card">
  <div class="stat">ms</div>
  <h3>Speed (latency)</h3>
  <p class="text-sm opacity-80">How long a user waits. We watch <b>p99</b>: the time that 99 out of 100 searches beat. The slow ones are what users notice.</p>
</div>

<div v-click class="card">
  <div class="stat">QPS</div>
  <h3>Capacity (throughput)</h3>
  <p class="text-sm opacity-80">Queries per second: how many searches one server can handle at once.</p>
</div>

<div v-click class="card red">
  <div class="stat">recall@k</div>
  <h3>Quality</h3>
  <p class="text-sm opacity-80">Did the right chunks make it into the top k results? 8 of 10 found means recall@10 = 0.8.</p>
</div>

<div v-click class="card red">
  <div class="stat">GB / $</div>
  <h3>Cost</h3>
  <p class="text-sm opacity-80">Mostly memory. Vectors in RAM are fast but expensive. Disk is cheap but slower.</p>
</div>

</div>

<div v-click class="takeaway mt-10">
Every technique in this talk is a trade between these four. Like a car: faster, safer, cheaper, roomier. You cannot max out all of them.
</div>

<!--
Before we improve anything, let's agree on what "better" means.

[click] Speed. We measure in milliseconds. We look at the slow searches, not only the average, because a system that is usually fast but sometimes takes two seconds feels broken. p99 means "99 out of 100 searches are faster than this".

[click] Capacity. How many searches per second one machine can serve before it slows down.

[click] Quality. The simplest measure is recall: if there are 10 chunks that should have come back and we found 8, recall is 0.8. Later I mention nDCG and MRR, which also reward putting the best result near the top.

[click] Cost. For vector search, the bill is mostly memory. Keeping everything in RAM is fast but expensive.

[click] Every slide from here on trades one of these for another. Compression saves money but can lose a little quality. Reranking improves quality but adds time. Keep this picture in mind.
-->

---
transition: slide-up
---

# Anatomy of a retrieval pipeline

<div class="mt-2 space-y-4">

<div class="lane">
  <div class="lane-title">Ahead of time: prepare the data (ingestion)</div>
  <div class="flow">
    <div class="node flex-1">Documents</div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Chunk<small>cut into pieces</small></div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Embed<small>turn into vectors</small></div><carbon:arrow-right class="arrow" />
    <div class="node db flex-1">Qdrant collection</div>
  </div>
</div>

<div class="lane">
  <div class="lane-title">Every time someone searches (query time)</div>
  <div class="flow">
    <div class="node flex-1">Query</div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Embed</div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Retrieve<small>find candidates</small></div><carbon:arrow-right class="arrow" />
    <div class="node flex-1">Fuse<small>merge result lists</small></div><carbon:arrow-right class="arrow" />
    <div class="node red flex-1">Rerank<small>re-order carefully</small></div><carbon:arrow-right class="arrow" />
    <div class="node red flex-1">Shape<small>freshness, variety</small></div><carbon:arrow-right class="arrow" />
    <div class="node db flex-1">LLM / UI</div>
  </div>
</div>

</div>

<div class="grid grid-cols-6 gap-2 mt-6 text-xs text-center">
  <div class="card">1. Preparing data</div>
  <div class="card">2. Searching fast</div>
  <div class="card">3. Saving memory</div>
  <div class="card red">4. Combining searches</div>
  <div class="card red">5. Better ranking</div>
  <div class="card red">6. Measuring</div>
</div>

<!--
Here is the whole journey on one slide. A pipeline just means a series of steps, where each step's output feeds the next.

The top row happens ahead of time. We cut documents into chunks, turn each chunk into vectors, and store them in a Qdrant collection.

The bottom row happens every time someone searches. We turn the question into a vector, find candidate chunks, merge results if we searched in more than one way, re-order the shortlist more carefully, and finally adjust for things like freshness before handing the results to the user or the AI.

Good news: almost all of the bottom row can run inside Qdrant in a single request, which keeps it fast.

The six boxes at the bottom are our agenda.
-->

---
layout: section
---

<div class="kicker">Part 1</div>

# Data modeling and ingestion

<p class="opacity-70">Getting your documents ready to be searched</p>

<!--
Part one: ingestion, which just means loading your documents into the database. Choices made here are hard to change later, because changing them means reloading everything.
-->

---
layout: two-cols
layoutClass: gap-8
---

# Step 1: cut documents into chunks

An embedding model works best on short text, so we cut long documents into **chunks**, like index cards.

<v-clicks>

- **Size**: too small and a chunk loses its context, too big and its meaning gets blurry. A few paragraphs is a good start.
- **Overlap**: repeat a sentence or two between neighbors, so ideas on the edge are not cut in half
- **Follow the structure**: cut at headings, and keep tables and code blocks in one piece
- **Search small, return big**: find the precise chunk, then give the AI the whole section around it

</v-clicks>

::right::

<img src="/gifs/chunking.gif" class="w-full mt-16 rounded-lg" alt="Animation: a document is cut at its headings into cards with a small overlap, and each card becomes one vector" />

<div v-click class="takeaway mt-6">
Bad chunks cannot be fixed later. Libraries like Chonkie do smart chunking for you.
</div>

<!--
Embedding models work best on short pieces of text, so the first step is to cut documents into chunks. Think of turning a book into index cards. The animation shows the whole idea: cut at the headings, keep a small overlap, and each chunk becomes one vector.

This step matters more than people expect: if the answer to a question gets split across two chunks, neither chunk fully matches the question, and no later step can fix that.

[click] Size: very small chunks lose context, very large chunks mix several ideas and the vector becomes a blurry average.

[click] Overlap: repeating a bit of text between neighboring chunks helps sentences that sit on a boundary.

[click] Follow the document's structure: cut at headings, and never split a table or a code block in the middle.

[click] And a useful trick: the piece you search does not have to be the piece you return. Search the small, precise chunk, then hand the AI the full section around it.

[click] You do not have to write chunking code by hand. Libraries like Chonkie do it for you.
-->

---
layout: two-cols
layoutClass: gap-8
---

# Save useful info with each chunk

The payload is the sticky note on each point. Fill it in when you load the data.

```python
models.PointStruct(
    id=chunk_id,
    vector={"dense": dense_vec},
    payload={
        "doc_id": "handbook-v3",      # which document
        "section": "Billing > Refunds",
        "text": chunk_text,           # the chunk itself
        "parent_text": section_text,  # the whole section
        "lang": "en",
        "updated_at": "2026-11-02T10:00:00Z",
    },
)
```

::right::

<div class="mt-24 space-y-3 text-sm">

<div v-click class="card">
<h3>To filter</h3>
<code>lang</code> lets you search "only English". <code>doc_id</code> lets you search inside one document.
</div>

<div v-click class="card">
<h3>To rank</h3>
<code>updated_at</code> lets you prefer newer documents (Part 5).
</div>

<div v-click class="card red">
<h3>To answer</h3>
<code>text</code> and <code>parent_text</code> are what you finally show the user or give to the AI.
</div>

</div>

<!--
Each point carries a payload, the sticky note we met in Part 0. Fill it in at load time, because adding a field later means reloading everything.

[click] Some fields are for filtering: the language, or which document a chunk came from.

[click] Some are for ranking: a date lets us prefer newer documents later.

[click] And the text fields are what we finally hand to the user or the AI. Storing the whole section next to each small chunk is the "search small, return big" trick from the previous slide.
-->

---

# Step 2: describe the collection

One point can store **several kinds of vectors** for the same chunk. Each one is good at something different.

<div class="grid grid-cols-[1.35fr_1fr] gap-6">

```python {*|1-2|4-6|7-14|16-19|*}{maxHeight:'340px'}
client.create_collection(
    collection_name="docs",
    vectors_config={
        # meaning: used to find candidates
        "dense": models.VectorParams(
            size=768, distance=models.Distance.COSINE),
        # word by word: only used to re-order a shortlist
        "colbert": models.VectorParams(
            size=128,
            distance=models.Distance.COSINE,
            multivector_config=models.MultiVectorConfig(
                comparator=models.MultiVectorComparator.MAX_SIM),
            hnsw_config=models.HnswConfigDiff(m=0),  # no search index
        ),
    },
    sparse_vectors_config={
        # keywords: exact word matches
        "bm25": models.SparseVectorParams(
            modifier=models.Modifier.IDF),
    },
)
```

<div class="space-y-3 text-sm">
  <div class="card"><span class="pill">dense</span> Captures <b>meaning</b>. "refund" matches "money back".</div>
  <div class="card"><span class="pill">sparse</span> Captures <b>exact words</b>. Great for error codes and product names.</div>
  <div class="card red"><span class="pill red">multivector</span> One small vector <b>per word</b>. Very precise, but big, so we only use it on a shortlist.</div>
  <div class="card"><span class="pill">payload</span> The sticky note: text, dates, tags.</div>
</div>

</div>

<!--
Now we tell Qdrant what to store. A point can hold several named vectors, each describing the same chunk in a different way. Think of describing a song by its mood, its lyrics, and its exact notes.

[click] We create one collection called docs.

[click] A dense vector, the kind of embedding we saw in Part 0. It captures meaning.

[click] A multivector, from a model called ColBERT, which stores one small vector per word. It is very precise but large, so we only use it to re-order a short list of candidates. Setting m to zero means "do not build a search index for this one", which saves a lot of memory. We will see why on the next part.

[click] And a sparse vector for BM25, a classic keyword scoring method. IDF is a statistic that makes rare words count more than common ones, and Qdrant computes it for us.

The point: one search can use meaning, keywords, and word-by-word matching together. We combine them in Part 4.
-->

---

# Step 3: let Qdrant create the embeddings

Send plain text and a model name. The vectors are created for you.

<div class="grid grid-cols-2 gap-6">

<div>

```python {*|3-4|5-6}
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
    using="bm25",   # which vector to search with
    limit=10,
)
```

</div>

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>Same model for storing and searching</h3>
The question and the documents must be embedded by the <b>same</b> model, or their vectors live on different maps. Using one model name in one place avoids that mistake.
</div>

<div v-click class="card">
<h3>Keyword vectors, too</h3>
<code>Qdrant/bm25</code> splits text into words and drops filler words like "the" for you. You can turn this off for things like code or product IDs.
</div>

<div v-click class="card red">
<h3>Trade-off</h3>
Creating embeddings takes computing power. For large models, a separate service with a GPU can still be faster.
</div>

</div>

</div>

<!--
You do not have to create the vectors yourself. With a Document object, you send the text and a model name, and the client or Qdrant Cloud creates the vector for you.

[click] Here we create a meaning vector with a small, free model.

[click] And a keyword vector with BM25, from the same text.

[click] The most important rule: documents and questions must use the same model. Two different models produce two different maps, and comparing positions across maps is meaningless. This mistake is surprisingly common.

[click] BM25 handles word splitting for you. Since 1.19 you can switch off the language processing for things like code or product identifiers.

[click] The trade-off is that embedding takes computing power, so for big models a dedicated GPU service may still be the better choice.
-->

---
layout: section
---

<div class="kicker">Part 2</div>

# Searching fast

<p class="opacity-70">How Qdrant avoids checking every single vector</p>

<!--
Part two. Comparing a question against every stored vector works for a thousand documents, but not for ten million. This part is about the index that makes search fast, and how filters fit in.
-->

---

# The search index: HNSW

Like driving: take the **highway** to the right area, then **local streets** to the exact address.

<div class="grid grid-cols-[1.75fr_1fr] gap-5 mt-2 items-center">

<img src="/gifs/hnsw-search.gif" class="w-full rounded-lg" alt="Animated HNSW search: the query hops across the top layer, drops down a layer, and repeats until it reaches the closest point" />

<div class="space-y-3 text-sm">

<div v-click class="card">
<b>Why an index?</b><br/>
<span class="opacity-80">Checking all 10 million vectors for every question is too slow. HNSW checks a tiny fraction and still finds almost all of the true nearest neighbors.</span>
</div>

<div v-click class="card">
<span class="pill">m</span> <b>roads per point</b> (default 16)<br/>
<span class="opacity-80">More roads: better results, more memory.</span>
</div>

<div v-click class="card red">
<span class="pill red">hnsw_ef</span> <b>how hard to look</b><br/>
<span class="opacity-80">Set per search. Higher: more accurate, a bit slower.</span>
</div>

</div>

</div>

<!--
HNSW stands for Hierarchical Navigable Small World. The name is scary, the idea is not.

Watch the animation. First, Qdrant links every point to its nearest neighbors, like local streets on the bottom layer. Then it copies a few points to higher layers and links them with long highways.

To search, start on the top layer and keep hopping to whichever neighbor is closer to the question, the red star. When no neighbor is closer, drop down a layer and continue with shorter hops. On the bottom layer we arrive at the closest point, and we only compared a fraction of all the points along the way.

[click] Why bother? Because comparing the question with every single vector is too slow at scale. The index lets us check a tiny fraction and still find almost all of the right answers. The catch: it is approximate. It can occasionally miss a result. We will measure that on the next slide.

[click] m is how many roads each point has. More roads means better results but more memory.

[click] hnsw_ef is how hard the search looks, and you can set it for each search. It is the easiest knob to try first.
-->

---

# Is the shortcut good enough?

HNSW is <b>approximate</b>: fast, but it can miss a result. You can check how much it misses.

<div class="grid grid-cols-[1fr_1.2fr] gap-6 mt-4">

<div>

| Setting | Results | Speed | Memory |
| :-- | :-: | :-: | :-: |
| raise `hnsw_ef` | better | a bit slower | same |
| raise `ef_construct` | better | same | same (slower to build) |
| raise `m` | better | a bit slower | more |

<div v-click class="takeaway mt-6">
Try settings in this order: <code>hnsw_ef</code> first (free to change), then <code>ef_construct</code>, and <code>m</code> last.
</div>

</div>

<div v-click>

### Compare with the slow, exact search

```python
fast = client.query_points("docs", query=v,
    using="dense", limit=10,
    search_params=models.SearchParams(
        hnsw_ef=128)).points   # uses the index

exact = client.query_points("docs", query=v,
    using="dense", limit=10,
    search_params=models.SearchParams(
        exact=True)).points   # checks every vector

found = {p.id for p in fast} & {p.id for p in exact}
print(len(found) / 10)   # e.g. 0.98 = 98% the same
```

<p class="text-sm opacity-70"><code>exact=True</code> skips the index and checks everything. It is slow, but it gives you the "true" answer to compare against.</p>

</div>

</div>

<!--
Because HNSW takes shortcuts, it can occasionally miss a result. Three settings control that trade.

hnsw_ef, how hard to look per search, costs a little time. ef_construct is the same idea but when the index is built, so it only makes building slower. m, roads per point, costs memory.

[click] My advice: change hnsw_ef first because it is free to change at any time, then ef_construct, and m last.

[click] And measure. Run the same query with exact equals true. That skips the index and checks every vector: slow, but perfectly accurate. Compare the two lists. If 98 percent match, your index is fine.

A useful lesson hides here: if even the exact search returns bad results, the problem is not the index. It is your chunks or your embedding model.
-->

---

# Search + filters

"Find documents about refunds, **but only in German, for customer acme**"

<div class="grid grid-cols-[1.3fr_1fr] gap-6 mt-2 items-center">

<img src="/gifs/filtered-search.gif" class="w-full rounded-lg" alt="Animation: a filter hides most points and the search gets stuck on an island; extra roads between matching points let it reach the right answer" />

<div class="space-y-2 text-sm">

<div v-click class="card">
<b>Filter after:</b> find the top 10, then drop non-matches.
<span class="text-red-300">You may get 2 results, not 10.</span>
</div>

<div v-click class="card">
<b>Filter before:</b> compare every matching document.
<span class="text-red-300">Slow if millions match.</span>
</div>

<div v-click class="card red">
<b>Qdrant: filter while searching</b>, with extra roads between matching points.
<span class="text-green-300">10 correct results, still fast.</span>
</div>

</div>

</div>

<div v-click class="takeaway mt-4">
To make this work, create a <b>payload index</b> on every field you filter on (next slide), ideally before loading your data.
</div>

<!--
Real searches almost always come with conditions: only this language, only this customer, only documents from this year. Filters are where vector databases differ the most.

[click] The naive way: search first, then throw away results that do not match. If you ask for 10 and only 2 match the filter, you get 2.

[click] The other naive way: find every matching document first, then compare each of them with the question. Correct, but slow if the filter matches millions.

[click] Qdrant checks the filter during the index walk. The animation shows the problem this solves: when a filter hides most points, the roads between the remaining ones break, and the search gets stuck on an island. So when you index a payload field, Qdrant adds extra roads between points that share a value, the green dashed lines, and the walk reaches the right answer. Qdrant also counts how many points match, and if very few do, it simply checks them all directly.

[click] All of this depends on payload indexes, which is the next slide. Create them before you upload, because the extra roads are built at indexing time.
-->

---

# Payload indexes

Like the index at the back of a book, but for a payload field. One per field you filter on.

<div class="grid grid-cols-[1fr_1.1fr] gap-6 mt-4">

<div>

| Type | Example filter |
| :-- | :-- |
| `keyword` | `lang = "de"`, `tenant = "acme"` |
| `integer` | `year >= 2024` |
| `float` | `price < 20.0` |
| `bool` | `is_public = true` |
| `datetime` | `updated_at` in the last 7 days |
| `text` | contains the word "invoice" |

</div>

<div>

```python
client.create_payload_index(
    "docs", field_name="lang",
    field_schema=models.PayloadSchemaType.KEYWORD,
)

client.query_points("docs", query=vec, using="dense",
    query_filter=models.Filter(must=[
        models.FieldCondition(key="lang",
            match=models.MatchValue(value="de")),
    ]),
    limit=10)
```

<div v-click class="card text-sm mt-3">
<b>Many customers in one collection?</b> Mark the customer field with <code>is_tenant=True</code> so each customer's data is stored together. More in the appendix.
</div>

</div>

</div>

<!--
A payload index is what it sounds like: an index on one payload field, so Qdrant can quickly find all points with a given value.

Pick the type that matches the data: keyword for exact text values like a language code, integer and float for numbers, datetime for dates, and text for searching words inside a field.

The code creates a keyword index on the language field, then runs a search with a filter. Must means "this condition has to be true".

[click] A common case: one collection shared by many customers, called tenants. Mark that field as a tenant field and Qdrant stores each customer's data together, which makes their searches faster. The appendix has the details.
-->

---
layout: section
---

<div class="kicker">Part 3</div>

# Saving memory

<p class="opacity-70">Compressing vectors without losing the right answers</p>

<!--
Part three is about cost. Vectors take a lot of memory, and memory is what you pay for. Here is how to shrink them.
-->

---

# How much memory do vectors need?

<div class="grid grid-cols-[1fr_1.3fr] gap-8 items-start">

<div>

<div class="card text-center py-6">
  <div class="text-sm opacity-70">One vector of 768 numbers</div>
  <div class="text-2xl font-mono mt-2">768 × 4 bytes = 3 KB</div>
  <div class="text-xs opacity-60 mt-2">each number is a 4-byte decimal (float32)</div>
</div>

<div class="card mt-4 text-center py-6">
  <div class="text-sm opacity-70">10 million chunks</div>
  <div class="stat mt-2">≈ 31 GB</div>
  <div class="text-xs opacity-60 mt-1">about 46 GB with the index and overhead</div>
</div>

</div>

<div>

### Same 10M vectors, compressed

| Format | Size | Smaller by |
| :-- | --: | --: |
| original (float32) | 30.7 GB | 1× |
| half precision (float16) | 15.4 GB | 2× |
| scalar, 1 byte per number | 7.7 GB | 4× |
| TurboQuant 4-bit | 3.8 GB | 8× |
| binary, 1 bit per number | 0.96 GB | 32× |

<div v-click class="takeaway mt-4">
The big idea: keep a <b>small, compressed copy in RAM</b> for fast searching, and keep the <b>originals on disk</b> to double-check the best results.
</div>

</div>

</div>

<!--
Let's do some simple math. A vector of 768 numbers, at 4 bytes each, is 3 kilobytes. That sounds tiny.

But 10 million chunks, which is not unusual for a company's documents, is about 31 gigabytes, and around 46 with the index and overhead. A server with that much RAM is expensive.

The table shows the same vectors in smaller formats. Binary, which keeps just one bit per number, is under a gigabyte.

[click] This leads to the main idea of this part: a small compressed copy lives in fast memory and is used to search. The full-size originals stay on cheap disk, and we only read a few of them to double-check the top results.
-->

---

# Quantization: compressing vectors

Like saving a photo as a smaller JPEG: much less space, almost the same picture.

<div class="grid grid-cols-[1.4fr_1fr] gap-6 mt-2">

<div>

| Method | Smaller by | In plain words |
| :-- | :-: | :-- |
| **Scalar** (int8) | 4× | Rounds each number to 1 byte. Safe default. |
| **TurboQuant** (4-bit) | 8× | Newer. Close to scalar quality at half the size. |
| **Binary** (1-bit) | 32× | Keeps only "positive or negative". Fastest, least precise. |
| **Product** | up to 64× | Most compression, lowest quality. Rarely needed. |

<div v-click class="takeaway mt-4">
How much quality you lose depends on your embedding model. Always test on your own data.
</div>

</div>

<div>

<img src="/gifs/quantization.gif" class="w-full rounded-lg" alt="Animation: eight decimal numbers become small whole numbers, then single bits, while the vector size shrinks from 3 KB to 96 bytes" />

```python
quantization_config=models.ScalarQuantization(
    scalar=models.ScalarQuantizationConfig(
        type=models.ScalarType.INT8))
```

<p class="text-sm opacity-70">Qdrant keeps the original vectors too, so nothing is lost for good.</p>

</div>

</div>

<!--
Quantization is a fancy word for compression. Like saving a photo as a smaller JPEG: you lose a little detail, but it still looks the same at a glance.

Scalar rounds every number to one byte. Four times smaller, and the quality loss is usually too small to notice. This is the safe default.

TurboQuant is Qdrant's newer method: similar quality to scalar, at twice the compression.

Binary keeps just one bit per number: is it positive or negative. Thirty-two times smaller and extremely fast, but less precise. It works best with large embedding models.

Product quantization compresses the most, but loses the most quality.

The animation shows the idea on eight numbers: decimals, then small whole numbers, then just ones and zeros, while the size shrinks. The code is the one setting that turns on scalar compression. Qdrant still keeps the originals.

[click] The honest caveat: the effect depends on your model. Test it on your data.
-->

---
layout: two-cols
layoutClass: gap-8
---

# Shortlist, then re-check

Search the compressed copy quickly, take a **longer list** than you need, then re-score it with the originals.

<img src="/gifs/shortlist.gif" class="w-full my-3 rounded-lg" alt="Animation: 40 candidates with fuzzy scores; after re-scoring with the original vectors, the true best match moves from 15th place into the top 10" />

::right::

<div class="mt-2 space-y-3 text-sm">

<div v-click class="card">
<h3>Why it works</h3>
Compressed scores are a little fuzzy: the true #1 might land at #15. A list of 40 gives it room to show up.
</div>

<div v-click class="card">
<h3>Change it any time</h3>
<code>oversampling</code> is set per search. Binary needs more (3 to 4×) than scalar (about 1.5 to 2×).
</div>

<div v-click class="card red">
<h3>The cost</h3>
Each re-score may read from disk. A bigger shortlist means more reads, so use fast SSDs.
</div>

```python
client.query_points("docs", query=vec, using="dense",
    limit=10,
    search_params=models.SearchParams(
        quantization=models.QuantizationSearchParams(
            rescore=True,      # re-check
            oversampling=4.0,  # 4x longer list
        )))
```

</div>

<!--
This is how compression keeps quality. It is like hiring: you quickly skim many CVs, shortlist 40, then read those 40 carefully and pick 10.

In the animation, the green card is the true best match, but the fuzzy compressed scores put it at 15th place, outside the top 10. So the first step asks for more results than needed: the limit times the oversampling factor, so 40. The second step re-scores those 40 with the original, exact vectors and returns the best 10.

[click] Why it works: compressed scores are slightly fuzzy, so a result that truly belongs at number 8 might appear at number 15. A longer shortlist catches it.

[click] Both settings can change per search, without rebuilding anything. Binary is fuzzier, so it needs a longer shortlist.

[click] The cost: re-scoring reads the originals, and if those are on disk, that means disk reads. Fast SSDs help.
-->

---
layout: section
---

<div class="kicker">Part 4</div>

# Combining searches

<p class="opacity-70">Meaning + keywords, then a careful second look</p>

<!--
Part four is the heart of the talk: searching in more than one way at the same time, merging the results, and then re-ordering the best ones, all in one request.
-->

---

# Why one kind of search is not enough

<div class="grid grid-cols-2 gap-6 mt-4">

<div class="card">
<h3>Query: <code>"error E1047 on X200 printer"</code></h3>

| Rank | Meaning (dense) | Keywords (BM25) |
| :-: | :-- | :-- |
| 1 | Printer troubleshooting overview | **E1047: paper feed sensor** |
| 2 | Common error codes explained | X200 spec sheet |
| 3 | Fixing paper jams | **E1047 firmware note** |

<p class="text-sm opacity-80 mt-2">Dense understands "printer problems". It does not know <b>E1047</b> is special.</p>
</div>

<div class="card red">
<h3>Query: <code>"my prints come out blank"</code></h3>

| Rank | Meaning (dense) | Keywords (BM25) |
| :-: | :-- | :-- |
| 1 | **Empty pages: ink and nozzles** | Print queue stays blank |
| 2 | **Faded or missing output** | Blank page in Word |
| 3 | Cleaning the print head | Blank lines in reports |

<p class="text-sm opacity-80 mt-2">BM25 matches the word "blank". Dense matches the <b>meaning</b>.</p>
</div>

</div>

<div v-click class="takeaway mt-6">
Meaning search handles different wording. Keyword search handles codes, names, and rare words. Using both, called <b>hybrid search</b>, is usually the single biggest quality win.
</div>

<!--
Why hybrid? Two examples from a support corpus.

On the left, a query with an error code. The dense model knows this is a printer problem and returns generic troubleshooting pages. It has no idea E1047 is a specific code. BM25 matches the code exactly.

On the right, a natural-language query. BM25 latches onto the word "blank" and returns irrelevant pages. The dense model understands the meaning.

[click] Each kind of search fails exactly where the other one succeeds. Running both and merging the results is called hybrid search. In most tests I have seen, adding keyword search to meaning search is the largest single improvement you can make, bigger than switching to a fancier embedding model.
-->

---

# Keyword search options

All of them create **sparse vectors**: mostly zeros, with a weight for each word that appears.

<div grid="~ cols-3 gap-4" class="mt-6">

<div v-click class="card">
<h3>BM25</h3>
<span class="pill">no AI model</span>
<p class="text-sm mt-2 opacity-80">The classic method behind search engines for decades. Rare words count more than common ones. Fast, free, and hard to beat. <b>Start here.</b></p>
</div>

<div v-click class="card">
<h3>SPLADE</h3>
<span class="pill">AI model</span>
<p class="text-sm mt-2 opacity-80">A model decides how important each word is, and adds related words ("car" also matches "vehicle"). Better, but slower.</p>
</div>

<div v-click class="card">
<h3>miniCOIL</h3>
<span class="pill">small AI model</span>
<p class="text-sm mt-2 opacity-80">Like BM25, but understands context: "bank" of a river is not a "bank" for money.</p>
</div>

</div>

<div v-click class="mt-8 grid grid-cols-2 gap-6 items-center">

```python
sparse_vectors_config={
    "bm25": models.SparseVectorParams(
        modifier=models.Modifier.IDF,  # rare words count more
    ),
}
```

<div class="takeaway">
Start with BM25. Only switch to a model-based option if your tests show keyword search is the weak part.
</div>

</div>

<!--
Keyword search uses sparse vectors. Picture a vector with one slot for every word in the vocabulary: almost all slots are zero, and only the words that appear in the text get a weight. That is why they are called sparse.

[click] BM25 is the classic. No AI model needed. It gives more weight to rare words, so "E1047" counts much more than "the". It is fast and surprisingly hard to beat.

[click] SPLADE uses a model to decide which words matter and also adds related words.

[click] miniCOIL keeps the BM25 idea but understands which meaning of a word is used.

[click] The configuration is one line. IDF is the "rare words count more" statistic, and Qdrant keeps it up to date for you.

My advice: start with BM25.
-->

---

# One request, many steps: a funnel

Each step looks at **fewer** results, so it can afford to be **more careful**.

<div class="grid grid-cols-[1.1fr_1fr] gap-6 mt-2">

<div class="flex gap-3 mt-2">
  <div class="flex flex-col justify-between items-center text-[10px] text-violet-300 w-14 text-center">
    <span>many results<br/>quick check</span>
    <div class="flex-1 w-1 my-2 rounded" style="background: linear-gradient(#8547ff, #dc244c)"></div>
    <span class="text-pink-300">few results<br/>careful check</span>
  </div>
  <div class="flow col flex-1">
    <div class="flex gap-3 w-full">
      <div class="node flex-1">meaning search<small>top 100</small></div>
      <div class="node flex-1">keyword search<small>top 100</small></div>
    </div>
    <carbon:arrow-down class="arrow" />
    <div class="node w-3/4">merge the two lists<small>keep 50</small></div>
    <carbon:arrow-down class="arrow" />
    <div class="node red w-3/4">word-by-word re-check<small>keep 20</small></div>
    <carbon:arrow-down class="arrow" />
    <div class="node red w-3/4">boost fresh or popular<small>keep 10</small></div>
    <carbon:arrow-down class="arrow" />
    <div class="node db w-1/2">your app</div>
  </div>
</div>

<div class="space-y-3 text-sm mt-4">

<div v-click class="card">
<h3>prefetch = "find candidates"</h3>
Each <code>prefetch</code> is one search that produces a list. You can have several, and nest them.
</div>

<div v-click class="card">
<h3>query = "score them"</h3>
The outer <code>query</code> decides how to re-order what the prefetches found.
</div>

<div v-click class="card red">
<h3>All inside Qdrant</h3>
The whole funnel is one request. No sending lists back and forth over the network.
</div>

</div>

</div>

<!--
This is the mental model that ties everything together: a funnel.

At the top, two quick searches each find 100 candidates: one by meaning, one by keywords. Then we merge the two lists and keep 50. Then a more careful word-by-word comparison keeps 20. Finally, small business rules like "prefer newer documents" pick the final 10.

Each step looks at fewer results than the one before, so it can afford to be slower and more careful.

[click] In Qdrant's Query API, each candidate search is called a prefetch.

[click] The outer query decides how to score and re-order what the prefetches found.

[click] And the entire funnel runs inside Qdrant as one request, which keeps it fast.
-->

---

# Merging two result lists

Meaning and keyword scores use different scales, so we compare **positions** in each list instead.

<div class="grid grid-cols-[1fr_1.15fr] gap-6">

<div>

### Reciprocal Rank Fusion (RRF)

<div class="text-sm opacity-90">

A result gets points for **how high it ranks** in each list. Ranking well in both lists wins.

<img src="/gifs/rrf-merge.gif" class="w-full mt-2 rounded-lg" alt="Animation: two ranked lists give each result points by position; results in both lists add their points, and the E1047 sensor fix ends up first" />

</div>

<div v-click class="text-sm opacity-80 mt-3">

**DBSF** is an alternative that looks at the scores themselves, after putting them on the same scale.

</div>

</div>

<div>

```python {*|3-10|11-12|*}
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
    query=models.FusionQuery(
        fusion=models.Fusion.RRF),   # merge by rank
    limit=10,
).points
```

<div v-click class="takeaway mt-3 text-sm">
A document can only be merged if a list found it. If keyword search stops at 100, its result #150 is lost.
</div>

</div>

</div>

<!--
Now we have two lists of results. How do we merge them? We cannot just add the scores, because a meaning score of 0.8 and a BM25 score of 12 are on completely different scales.

Reciprocal rank fusion ignores the raw scores and only looks at positions. In the animation, the first place in a list earns a third of a point, and each lower place earns a bit less. A document found by both lists adds its points together. The E1047 fix is only third by meaning, but first by keywords, so it wins overall.

[click] DBSF is the alternative: it puts both sets of scores on the same scale first, then adds them.

[click] In code: two prefetches, one per kind of search, each with its own limit.

[click] Then the fusion query that merges them by rank. You can also give one list more weight than the other.

[click] One thing people forget: the merge can only use what each list returned. If the right document is result 150 and the list stops at 100, it is gone. Generous prefetch limits help more than fine-tuning the merge.
-->

---

# Building the funnel, step by step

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
Let's build the funnel in code, one step at a time. Each step adds one idea.

Stage one is the simple search from Part 0: one meaning search, top 10.

[click] Stage two adds the shortlist idea from Part 3: search the compressed vectors quickly for 200 candidates, without double-checking, then the outer query re-scores those 200 with the exact vectors and keeps 10.

[click] Stage three adds hybrid search: a meaning search and a keyword search, merged with RRF down to 50, and then the word-by-word ColBERT vectors re-order those 50. ColBERT only ever sees 50 points, which is why it does not need its own search index.

[click] Stage four adds a filter. Put it at the top level and it applies to every search inside, so all of them only look at this customer's documents.

All of this is one request.
-->

---
layout: two-cols
layoutClass: gap-8
---

# ColBERT: word by word

A normal embedding squeezes a whole chunk into **one** vector. ColBERT keeps **one vector per word**.

<v-clicks>

- Each question word finds its best match in the document, and the scores are added up (**MaxSim**)
- Catches precise matches that one averaged vector blurs away
- **ColPali** does the same with images of pages, so PDFs and scans need no text conversion
- The catch: a 300-word chunk needs **300 vectors**, not 1

</v-clicks>

<div v-click class="takeaway mt-5">
Too big to search everything with it. Use it only to re-order a shortlist of 50 to 100.
</div>

::right::

<div class="mt-6">

<img src="/gifs/colbert-maxsim.gif" class="w-full rounded-lg" alt="Animation: each question word finds its best matching document word, and the best scores are added up" />

<div v-click class="card mt-4 text-sm">
<h3>Keep it cheap</h3>
A 300-word chunk is ~150 KB instead of 3 KB. So: no search index (<code>m=0</code>), store on disk, and only read the shortlist.
</div>

</div>

<!--
A regular embedding squeezes the whole chunk into one vector, like summarizing a paragraph in one sentence. ColBERT keeps a small vector for every word, so nothing is averaged away.

[click] Scoring works like the animation on the right: for each word in the question, find the most similar word in the document, and add those best matches up. "reset" matches "restart", "router" matches "router". That is called MaxSim.

[click] It catches precise matches that a single vector can miss.

[click] ColPali applies the same idea to pictures of pages, so you can search PDFs and scanned documents directly.

[click] The cost is size: one vector per word means hundreds of vectors per chunk, about 150 kilobytes per chunk instead of 3. Fifty times more.

[click] So we never search everything with it. We only use it to re-order a shortlist.

[click] And we keep it cheap: no search index, stored on disk, and compressed.
-->

---
layout: section
---

<div class="kicker">Part 5</div>

# Better ranking

<p class="opacity-70">Similar is not always best: freshness, popularity, and variety</p>

<!--
Part five. The most similar result is not always the most useful one. Users also care about how recent, how popular, and how varied the results are.
-->

---

# Boosting: adjust the score with your own rules

"Prefer **newer** documents, and **FAQ** pages a little."

<div class="grid grid-cols-[1.25fr_1fr] gap-6">

<div style="--slidev-code-font-size: 11px; --slidev-code-line-height: 17px;">

```python {*|3-6|9-10|11|12-14|*}
from qdrant_client import models as m

fresh = m.ExpDecayExpression(exp_decay=m.DecayParamsExpression(
    x=m.DatetimeKeyExpression(datetime_key="updated_at"),
    target=m.DatetimeExpression(datetime="2026-12-14T00:00:00Z"),
    scale=30 * 86400, midpoint=0.5))  # 30 days old = half the bonus

client.query_points("docs",
    prefetch=hybrid_prefetch,  # the search from Part 4
    query=m.FormulaQuery(formula=m.SumExpression(sum=[
        "$score",                        # the search score
        m.MultExpression(mult=[0.2, fresh]),  # + freshness bonus
        m.MultExpression(mult=[0.1, m.FieldCondition(  # + FAQ bonus
            key="section", match=m.MatchAny(any=["FAQ"]))]),
    ])),
    limit=10)
```

</div>

<div class="space-y-3 text-sm">

<div class="card">
<h3>In plain words</h3>
final score = search score + 0.2 × freshness + 0.1 if it is an FAQ
</div>

<div v-click class="card red">
<h3>Keep the bonuses small</h3>
Search scores are often below 1. A bonus of 5,000 "views" would drown them out. Scale bonuses to a similar range.
</div>

<div v-click class="card">
<h3>It only re-orders</h3>
Boosting works on the results the search found. It cannot bring back a document the search missed.
</div>

</div>

</div>

<!--
Score boosting lets you write your own ranking rule as a formula, and Qdrant runs it for you.

The rule here, in plain words: final score equals the search score, plus a freshness bonus, plus a small bonus for FAQ pages.

[click] The freshness bonus fades over time: a document updated today gets the full bonus, a 30-day-old one gets half, and very old ones get almost nothing.

[click] We apply the formula on top of the search from Part 4.

[click] Start from the search score.

[click] Add the freshness bonus, weighted at 0.2, and a 0.1 bonus when the section is FAQ.

[click] The most common mistake: a bonus on a much bigger scale. Search scores are often below 1, so adding a raw view count of 5,000 would make popularity the only thing that matters.

[click] And boosting only re-orders. If the search did not find a document, no bonus can bring it back.
-->

---

# Variety: avoid repeating the same page

If 8 of your top 10 results are chunks from the same page, the AI reads the same thing 8 times.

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

<p class="text-sm opacity-80">Picks results one at a time, and skips ones too similar to what it already picked. Like building a playlist that is not 10 versions of the same song.</p>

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

<p class="text-sm opacity-80">A strict rule: at most 2 chunks from each document, and 5 different documents in total.</p>

</div>

</div>

<!--
A classic problem in AI assistants: the top ten chunks all come from the same document, often neighbors saying the same thing. The AI's limited reading space is filled with repetition.

Two tools fix this.

MMR, which stands for maximal marginal relevance, picks results one at a time, and each time it prefers results that are relevant but different from what it already picked. Diversity 0 means "only relevance", 1 means "only variety". 0.5 is a good start.

Grouping is a strict rule: group by document, return five different documents with at most two chunks each.

Use grouping when you have a document ID to group by. Use MMR when the repetition comes from different documents saying the same thing.
-->

---

# Should you add a cross-encoder?

A cross-encoder is an AI model that reads the question and a document **together** and scores how well they match. Most accurate, but slowest.

<div class="grid grid-cols-[1fr_1fr] gap-8 mt-6">

<div>

| Re-ordering method | Runs in | Cost for 50 results |
| :-- | :-- | :-- |
| RRF / DBSF | Qdrant | ~free |
| ColBERT MaxSim | Qdrant | low |
| Cross-encoder | your service / API | 50 model passes |
| LLM judge | API | highest |

</div>

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>Worth it when</h3>
The right document is in the top 50, but not near the top. The search <b>found</b> it, but put it in the wrong place. That is a <b>ranking</b> problem.
</div>

<div v-click class="card red">
<h3>Not worth it when</h3>
The right document is not in the top 50 at all. Re-ordering cannot help: fix chunking, add hybrid search, or fetch more candidates.
</div>

<div v-click class="card">
<h3>Keep it bounded</h3>
Only re-order 20 to 50 results, and set a time limit. If the model is slow, use the original order.
</div>

</div>

</div>

<!--
So far, the question and each document were turned into vectors separately and then compared. A cross-encoder instead reads the question and the document together, like a person would. That makes it the most accurate option, and also the slowest, because it runs the model once per result, outside Qdrant.

[click] Here is a simple rule. If the right document is somewhere in the top 50 but not near the top, the search found it but ranked it badly, and a cross-encoder helps.

[click] If the right document is not in the top 50 at all, re-ordering cannot help. The search itself has to find it first.

[click] And if you add one, keep it on a leash: a fixed number of results, a time limit, and a fallback to the original order, so one slow model call does not slow down every search.
-->

---
layout: section
---

<div class="kicker">Part 6</div>

# Measuring

<p class="opacity-70">How to know if a change actually helped</p>

<!--
Part six. Every idea so far is a guess until you measure it on your own data.
-->

---

# Test with an answer key

Do not judge by trying a few searches by hand. Build a small test set.

<div class="grid grid-cols-[1fr_1.2fr] gap-6">

<div class="space-y-3 text-sm">

<div v-click class="card">
<h3>1. Write an answer key</h3>
100 to 500 real questions, each with the chunks that <b>should</b> come back. Include hard ones: error codes, typos, "not" questions.
</div>

<div v-click class="card">
<h3>2. Score each setup</h3>
<b>recall@10</b>: how many right chunks made the top 10.<br/>
<b>nDCG@10</b> and <b>MRR</b>: also reward putting the best one <b>first</b>.
</div>

<div v-click class="card red">
<h3>3. Change one thing at a time</h3>
Write down quality <b>and</b> speed for every setup, so you know which change helped.
</div>

</div>

<div v-click="2">

```python
from ranx import Qrels, Run, evaluate

# the answer key: {question_id: {chunk_id: 1}}
qrels = Qrels(labels)

def run_pipeline(search) -> Run:
    return Run({
        qid: {str(p.id): p.score for p in search(q)}
        for qid, q in queries.items()
    })

for name, search in setups.items():
    print(name, evaluate(qrels, run_pipeline(search),
          ["recall@10", "ndcg@10", "mrr"]))
```

<div class="text-xs opacity-70 mt-2">
<code>setups</code> maps names like <code>dense_only</code> and <code>hybrid</code> to search functions. <code>ranx</code> is a free Python library that computes the scores.
</div>

</div>

</div>

<!--
Measuring is where most projects are weakest. Trying three searches by hand and saying "looks good" is not a test.

[click] First, build an answer key: a few hundred real questions, each with the chunks that should come back. Take them from real user searches if you can, and add hard cases on purpose.

[click] Second, score each setup. Recall at 10 asks how many of the right chunks made the top 10. nDCG and MRR also reward putting the best result first, which matters when an AI reads only the top few.

[click] Third, change one thing at a time and record both quality and speed. Otherwise you will not know which change helped.

The code uses ranx, a free library: write each setup as a search function, run the answer key through it, and compare the scores side by side.
-->

---

# Where does the time go?

<div class="grid grid-cols-[1.2fr_1fr] gap-8 mt-2">

<div>

| Step | Typical time | How to speed it up |
| :-- | --: | :-- |
| Embed the question (API call) | 30 to 150 ms | smaller or local model, cache |
| Network to Qdrant | 1 to 5 ms | same region, gRPC |
| Hybrid search + merge | 2 to 20 ms | compression, `hnsw_ef`, limits |
| ColBERT re-order (50) | 5 to 20 ms | fewer candidates |
| Cross-encoder (50) | 50 to 300 ms | time limit, smaller model |

<div v-click class="takeaway mt-4">
Measure before you optimize. The vector search itself is often the <b>fastest</b> step.
</div>

</div>

<div class="space-y-3 text-sm">

<div v-click class="card">

```python
client = QdrantClient(url=URL, prefer_grpc=True)
```
gRPC: a faster way to talk to Qdrant than plain HTTP.

</div>

<div v-click class="card">

```python
client.query_batch_points("docs", requests=[
    models.QueryRequest(query=v, using="dense", limit=10)
    for v in vectors])
```
Send many searches in one request.

</div>

<div v-click class="card red">
After a restart, run a few warm-up searches: data loads from disk the first time it is used.
</div>

</div>

</div>

<!--
Where does the time go in one search? These are rough ranges, so measure your own.

Turning the question into a vector through an external API is often the slowest step. The network hop to Qdrant is small if both are in the same region. The search itself, even hybrid, usually takes a few to a few tens of milliseconds. A cross-encoder can be the slowest of all.

[click] So measure first. Teams sometimes spend a week tuning the index to save 3 milliseconds while the embedding call takes 120.

[click] Simple wins: gRPC is a faster protocol than plain HTTP for sending vectors.

[click] If you have several searches at once, send them in one request.

[click] And after a restart, run a few warm-up searches, because data stored on disk is loaded the first time it is used, and that first search is slow.
-->

---

# Reference architecture

<div class="grid grid-cols-[1fr_auto_1fr_auto_1fr_auto_auto] gap-2 items-center mt-2">

<div class="lane h-full">
  <div class="lane-title">Ingest</div>
  <div class="flow col">
    <div class="node w-full">Docs</div><carbon:arrow-down class="arrow" />
    <div class="node w-full">Chunk<small>follow headings</small></div><carbon:arrow-down class="arrow" />
    <div class="node w-full">Embed<small>meaning, keywords, per word</small></div><carbon:arrow-down class="arrow" />
    <div class="node w-full">Upload<small>in batches</small></div>
  </div>
</div>
<carbon:arrow-right class="arrow" />
<div class="lane h-full" style="border-color: rgba(220,36,76,0.45)">
  <div class="lane-title">Qdrant collection</div>
  <div class="flow col">
    <div class="node db w-full">dense<small>compressed copy in RAM</small></div>
    <div class="node db w-full">bm25<small>keywords</small></div>
    <div class="node db w-full">colbert<small>no index, on disk</small></div>
    <div class="node w-full">payload indexes<small>for filters</small></div>
  </div>
</div>
<carbon:arrow-right class="arrow" />
<div class="lane h-full">
  <div class="lane-title">One Query API request</div>
  <div class="flow col">
    <div class="node w-full">search<small>meaning + keywords</small></div><carbon:arrow-down class="arrow" />
    <div class="node w-full">merge (RRF)</div><carbon:arrow-down class="arrow" />
    <div class="node red w-full">re-order (ColBERT)</div><carbon:arrow-down class="arrow" />
    <div class="node red w-full">boost / variety</div>
  </div>
</div>
<carbon:arrow-right class="arrow" />
<div class="node db">LLM</div>

</div>

<div class="node red mt-4 flex items-center justify-center gap-2">
  <carbon:renew /> Test loop: answer key, recall@10, speed. The results tell you which step to improve next.
</div>

<!--
Putting it all together.

Preparing data: cut documents into chunks along their headings, create three kinds of vectors per chunk, and upload them in batches.

The collection: meaning vectors with a compressed copy in memory, keyword vectors, ColBERT vectors on disk without an index, and payload indexes for the fields we filter on.

The search: one request that searches by meaning and keywords, merges the lists, re-orders the shortlist, and applies boosts or variety rules.

And the bottom arrow is the most important one: the test results feed back into the first steps. When quality drops, the fix is often in the chunking, not in the index.
-->

---

# Your starter recipe

If you remember one slide, make it this one.

<div class="grid grid-cols-2 gap-x-8 gap-y-3 mt-6 text-sm">

<div v-click class="card"><span class="pill">1</span> <b>Chunk by structure</b>: a few paragraphs each, cut at headings, with a little overlap.</div>
<div v-click class="card"><span class="pill">2</span> <b>Store useful payload</b>: text, document id, language, date. Index the fields you filter on.</div>
<div v-click class="card"><span class="pill">3</span> <b>Go hybrid</b>: a meaning vector plus BM25 keywords, merged with RRF.</div>
<div v-click class="card"><span class="pill">4</span> <b>Compress when memory grows</b>: scalar quantization, with re-scoring on.</div>
<div v-click class="card red"><span class="pill red">5</span> <b>Re-order the shortlist</b> only if tests show the right result is found but ranked low.</div>
<div v-click class="card red"><span class="pill red">6</span> <b>Measure everything</b>: an answer key, recall@10, and speed, one change at a time.</div>

</div>

<!--
Here is the whole talk as a checklist you can follow on your first project.

[click] Chunk by the document's structure.

[click] Store useful information in the payload, and index the fields you filter on.

[click] Use hybrid search: meaning plus keywords, merged with RRF. This is usually the biggest win.

[click] When your data grows and memory gets expensive, turn on scalar quantization with re-scoring.

[click] Only add re-ordering steps like ColBERT or a cross-encoder when your tests show they help.

[click] And measure every change with an answer key.

The appendix after the last slide covers the advanced topics, for when you outgrow this recipe.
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

<div class="mt-6 text-lg opacity-90">Find the right pages first. Everything else builds on that.</div>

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
To summarize: retrieval is a series of steps, not a single search call. Good chunks set the upper limit on quality, hybrid search finds more of the right results, compression keeps the cost down, a careful second look improves the order, and testing tells you which step to work on next.

The links here go deeper on each part, and the appendix after this slide covers the advanced topics. Thank you, and I am happy to take questions.
-->

---
layout: section
---

<div class="kicker">Appendix</div>

# Going deeper

<p class="opacity-70">Advanced topics for when you outgrow the starter recipe</p>

<!--
The rest of the deck is reference material. We will not cover it in the talk, but it is here for when your project grows: storage formats, loading large amounts of data, many customers in one collection, memory placement, and scaling across servers.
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

# Tuning recipes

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
