---
title: "Reading Leveson as a Platform Engineer"
slug: reading-leveson-as-a-platform-engineer
date: 2026-12-23
kind: essay
tags: [safety-engineering, reliability-engineering, platform-engineering]
status: published
---

Why reliable components don't necessarily make a safe system.

I've spent quite a bit of my career working with systems where reliability really matters. I've supported applications where people's health and lives were potentially at risk, and I've been an incident responder and incident commander on systems where downtime had significant financial consequences.

Something I've always found particularly interesting is the retrospective. If you keep pulling on the thread of an incident, you quite often find yourself looking at things that have very little to do with the software itself.

## A production incident

I remember an incident where we noticed a number of shared services in a multi-tenant production cluster were being deleted. We declared an incident and went through the usual process of trying to work out what was happening.

It turned out that an engineer was running a command against what they thought was a development environment. They were actually pointing at production.

We stopped the deletions and recovered the services. But it was in the aftermath of the incident that I started thinking about some rather different questions.

How had the engineer been given access to production? What did our onboarding process look like? Had we given them enough context to understand the environment they were working in? Did they have someone to ask if they were unsure?

The command itself had done what it was supposed to do. Making it more reliable wouldn't have prevented the incident.

## Reading Leveson

I started looking for research that approached these sorts of problems more systemically. One of the books I came across was "Engineering a Safer World: Systems Thinking Applied to Safety," by Nancy Leveson. I also read quite a bit of John Allspaw's work.

What I found particularly interesting about Leveson was that she had modelled something I'd seen in practice but hadn't really been able to articulate.

In Chapter Two she challenges the assumption that improving the reliability of individual components necessarily improves the safety of the system. Reliability is concerned with whether something performs as specified under given conditions. Safety is concerned with preventing unacceptable losses. The two are related, but they aren't the same thing.

In the production incident, the deletion mechanism worked. The problem was in the relationship between the tooling, the engineer, their understanding of the environment, and the organisational processes around them. Safety, in this view, is an emergent property of the system as a whole.

## What are we actually trying to prevent?

As a tech lead, I used to run risk sessions where we'd work through the various components of a system, look at what might happen if each one failed, and consider the impact and potential mitigations.

I still think there's value in doing that. What I've started to question is whether we're looking through quite a narrow lens.

Perhaps a better place to start is by asking what losses we're actually trying to prevent. An application that answers a fairly trivial question has a very different set of consequences from one that supports a threat-to-life service. The amount of effort we put into reliability ought to reflect those differences.

And sometimes the things we need to change aren't technical at all. They might be how we onboard people, how we communicate risk, or how we give engineers the context they need to make decisions.

## Final thoughts

The more I read about safety engineering, the more I find myself looking beyond the individual components that we build and operate.

I don't think we need to stop caring about reliability. I do think we need to be a little more deliberate about what we're trying to achieve by making something reliable.

Perhaps the question we should be asking is not just whether our systems work, but what can happen when they do.
