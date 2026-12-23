---
title: About
slug: about
date: 2026-07-07
updated: 2026-12-23
kind: note
tags: []
status: published
---

I'm Jason Birchall. I'm a student of complex systems: how they work, how they fail and what failures can teach us. I'm also a technologist who cares about reliability and about keeping the software people depend on safe.

## What I do

Most of my work is building internal tools for development teams (read Platform Engineering). Things like deploy pipelines, paved roads, and sensible defaults that make engineering organisations faster and safer. For several years that meant leading site reliability engineering (SRE) for GOV.UK, trying my best to make platform engineering work in a large organisation with a high throughput site. In August 2026 I joined Mozilla as a staff engineer to work on their extensions ecosystem. It's something a little different, but I lean on my experience building good quality software and software teams.

I studied Computer Science part-time with the Open University alongside full-time work, and graduated with first-class honours. I enjoyed it enough that I'm about to start a master's in systems engineering, which is where the questions on this site have been leading me.

## What I'm interested in

The questions I keep coming back to are about safety, reliability and resilience: what stops a system doing harm, what keeps it doing what people expect, and how it copes when conditions change in ways nobody planned for. All three are properties of a whole system, the people in it included, which is why complex systems sits underneath the lot.

A lot of what we do in software engineering is habit. Some of it has good evidence behind it, and some of it we repeat because everyone else does. I'd like to know which is which. So I read the research, and then I try to do something with it: run a small experiment, build a tool, change how I work, and write down what happened. I find the reading doesn't stick until I've built something with it, and the building goes better when I've read what other fields have already worked out.

The [research](/research) page groups what I've written by theme, and the [now](/now) page says what I'm working on at the moment.

## How I like to work

I like small things that can be understood. I'd sooner build in response to friction I've actually seen than complexity I'm guessing at: start small, measure whether it helped and go from there. If a check can be made deterministic, I'd rather a tool enforced it than have a person, or a model, remember it. And when someone tells me a thing is fixed, I want to see the evidence, ideally produced by something other than whoever did the fixing.

## Disclosures

The views here are mine. I've worked for organisations whose work I care about, GOV.UK before and Mozilla now, but nothing on this site is written on their behalf, and nothing has been reviewed or approved by them. If a post is wrong, it's wrong because of me. Feel free to shout or debate me using the Mastodon link below. I'd love to hear your thoughts.

Nothing here is sponsored. Nobody has paid me to write about a product, a tool, or anything else, and there are no affiliate links. I mention tools because I use them. If that ever changes, I'll disclose it in the post itself and note it here.

## Colophon

I built this site the way I wish more of the web worked, which mostly means leaving things out. There's no JavaScript, no cookies, no trackers, and no ads. The logs strip IP addresses and user agents before they're written, so your visit isn't recorded anywhere, including here. The feed at /feed.xml carries full posts, because a feed that makes you click through isn't a feed.

The stack is small on purpose: Django, SQLite, one Hetzner box, rootless Podman. Everything you're reading started as a Markdown file in git, and the site rebuilds itself by pulling signed commits, so the server holds no credentials worth stealing. A few hundred lines of hand-written CSS cover the lot.

It's all free software: [source on Codeberg](https://codeberg.org/jasonbirchall/blog), code under MIT, prose under CC BY-SA 4.0. Take what's useful.
