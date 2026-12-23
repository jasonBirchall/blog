---
title: "Reading Leveson as a Platform Engineer"
slug: reading-leveson-as-a-platform-engineer
date: 2026-12-23
kind: essay
tags: [safety-engineering, reliability-engineering, platform-engineering]
status: published
discuss: https://fosstodon.org/@jasonbirchall/117835504510911575
---

_Why reliable components don't necessarily lead to a safe system._

I've spent a lot of my career working on systems where reliability is absolutely critical. I've worked on systems where people's lives and health were at stake and I've been an incident responder and incident commander on systems where the cost of downtime was very much in the pocket book.

Something I've always found fascinating is the retrospective. If you keep pulling on the thread of an incident you quite often end up looking at things that have nothing to do with the software at all.

## A production incident

We were aware of an incident where a number of the shared services within a multi-tenant production cluster were being deleted. We raised an incident and went through the normal process of trying to establish what was going on.

It transpired that an engineer was running a command against what they thought was a dev environment. They were in fact pointing at production.

We stopped the deletions and got the services back. It was in the wake of the incident that I started thinking about a whole different set of questions.

How the engineer got access to production? What was our onboarding process like? Had we given them sufficient context to understand the environment they were working in? Did they have a point of contact they could go to if they had any questions?

The command did exactly what it was meant to do. Making it more reliable wouldn't have stopped the incident.

## Reading Leveson

I started looking for research that was more systematic in its approach to these sorts of problems. One of the books I came across was 'Engineering a Safer World: Systems Thinking Applied to Safety' by Nancy Leveson. I also read a fair bit of John Allspaw.

What was so interesting about Leveson was that she had actually modelled something that I'd seen in practice but had never really been able to put into words.

In Ch2 she challenges the notion that improving the reliability of the individual components will in any way improve the safety of the system. Reliability is about whether the component performs as specified under the specified conditions. Safety is about preventing unacceptable loss. They're related, but they're not the same.

The deletion mechanism itself worked. The problem was in the relationship between the tooling, the engineer and their understanding of the environment and the processes that existed around them. Safety in that scenario was an emergent property of the system as a whole.

## What are we actually trying to prevent?

As a tech lead, I used to run risk sessions where we'd go through the various parts of the system, consider what would happen if each failed, and assess the impact and mitigation.

I still think there's value in that. What I'm starting to question is whether we're looking at it through such a narrow lens.

Perhaps the best place to start is by asking what losses we're actually trying to avoid. The consequences of an application that just answers a fairly trivial question are very different from the consequences of one that supports a life-threatening service. The amount of effort we put into reliability should reflect that.

Sometimes the things we need to change aren't technical at all. They could be as much to do with how we onboard people, how we communicate risk or how we give engineers the context they need to make decisions.

## Final thoughts

The more I read about safety engineering the more I find myself looking beyond the individual bits and pieces that we build and operate.

I don't think we need to stop caring about reliability. I do think we need to be a bit more mindful about what it is we're actually trying to achieve by making something reliable.

Perhaps the question we should be asking is not simply whether our systems work, but what happens when they do.
