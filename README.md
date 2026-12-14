# slidev Slides

This repository contains my collection of slides created with [Slidev](https://sli.dev/).

## 📚 Decks

| Folder | Talk | Live |
| :-- | :-- | :-- |
| [`retrieval-pipelines`](./retrieval-pipelines) | Designing High-Performance Retrieval Pipelines Using Qdrant | [open](https://not-lain.github.io/slides/retrieval-pipelines/) |
| [`qdrant`](./qdrant) | Building RAG pipelines with Chonkie | [open](https://not-lain.github.io/slides/qdrant/) |

All decks deploy to GitHub Pages from `.github/workflows/deploy.yml`, with an index page at the site root.

## 🚀 Getting Started

### Prerequisites

Make sure you have [Node.js](https://nodejs.org/) and [`pnpm`](https://pnpm.io/) installed.

### Run Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com/not-lain/slides.git
   cd slides
   ```

2. **Navigate to a slide project:**
   ```bash
   cd retrieval-pipelines   # or: cd qdrant
   ```

3. **Install dependencies:**
   ```bash
   pnpm install
   ```

4. **Start the development server:**
   ```bash
   pnpm dev
   ```

The slides will be available at `http://localhost:3030`.

---

## 🛠️ Built With

- [Slidev](https://sli.dev/) - Presentation tool for developers.
- [Vue.js](https://vuejs.org/) - Powering the interactive components.
- [UnoCSS](https://unocss.dev/) - Atomic CSS engine.
