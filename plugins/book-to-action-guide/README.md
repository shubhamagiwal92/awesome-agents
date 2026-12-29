# book-to-action-guide

Turns a nonfiction book you supply into a chapter-by-chapter guide for your own goals. Each chapter gets the main lesson, the concepts in plain words with examples from your life, and one action to start this week. It ends with a dated plan.

## What it reads

- The book file you give it
- What you tell it about your role, goals and limits. Sharing your income is optional.
- In Claude Code, it can read other files your session has access to

## What it can change

It creates one new guide, as a document or a Markdown file. It is told not to overwrite existing files without asking. When run as a Claude Code agent, it cannot run commands, browse the web or send anything. When run as a skill, your AI tool's own permissions apply instead.

## Where data goes

The book's text and your answers go to the AI tool you run it in, under that tool's privacy terms. If the guide is made in a connected document service, it is stored there too. The plugin itself has no external connections.

Your guide may contain personal details, so check it before you share or commit it. Use only books you have the right to use.

## Install

In Claude Code:

```text
/plugin marketplace add shubhamagiwal92/awesome-agents
/plugin install book-to-action-guide@awesome-agents
```

Or with npx, for every project on your computer (Node.js 20 or later):

```bash
npx --allow-git=root github:shubhamagiwal92/awesome-agents install book-to-action-guide --target claude --global
```

Use `--target cursor` or `--target copilot` for those tools. Leave out `--global` to install into the current folder only. See the [main README](../../README.md#install-with-npx) for updating and removing it.

## Setup

None. It needs no accounts or keys.

## Example

Attach or name the book file, then type:

```text
/book-to-action-guide Explain ./my-book.pdf for me. I'm a new team lead,
I want to run better one-to-ones within three months, and I have two hours a week.
```

Shortened result, using a made-up book:

> **Chapter 2: Ask before you advise**
> **The learning:** People act on answers they reach themselves.
> **Work on now:** Open your next one-to-one with two questions before giving any advice.
> **Done when:** You've done it in three meetings and noted what changed.
