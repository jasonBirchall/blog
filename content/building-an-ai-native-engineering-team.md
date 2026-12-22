---
title: "Beyond Prompt Engineering: Building an AI-Native Engineering Team"
slug: building-an-ai-native-engineering-team
date: 2026-11-30
kind: essay
tags: [software-engineering, ai-native-engineering, platform-engineering]
status: published
---

I've been spending quite a bit of time recently thinking about what an AI-native platform engineering team should look like.

If we're building an engineering team today, having learned what we know about LLMs and agentic workflows, should we be doing things any differently? Where does our documentation go? How do we share our tooling? How do we make decisions? Are any of our existing engineering processes still actually relevant?

One concept I came across fairly recently that I found quite interesting was the H0-H3 AI harness engineering framework.

## What is harness engineering?

There's a huge amount of discussion as to which LLM is best for software engineering. That's obviously a very important question. I think there's an equally interesting question to be asked about the environment in which the model is operating.

If we take the same model and just give it better tooling, better context, better documentation and better feedback then how much more capable does it become?

The research paper 'AI Harness Engineering: A Runtime Substrate for Foundation-Model Software Agents' by Hailin Zhong and Shengxin Zhu looks at this in four increasingly capable harness configurations (H0 to H3).

I really like this conceptual model as it gives us something quite tangible to aim for as platform engineers.

## H0: Give the agent a task

I suspect this is where most engineers start.

You point Claude Code (or some other coding agent) at a Jira ticket, give it access to the repo and see what happens.

The agent walks through the repo, works out how things are structured, identifies the right files, makes the changes and then attempts to verify them.

This can work rather well actually. The agent is effectively working out its working environment from first principles.

Imagine onboarding a new engineer every morning and having them working independently by the afternoon. You'd be spending a lot of time explaining how things work.

That's pretty much what we're doing with agents at H0.

## H1: Standardised tooling

H1 defines a set of tools and protocols that the agent can use to operate in its environment.

Rather than have the agent work out how to build, test and run a repository each time, we give it a consistent interface.

This has me thinking about some of the things we already do within the team.

We have a number of scanners running in GCP, deployed to Cloud Run. Some are in Rust, some are in Node.js but they're pretty much architecturally the same. They all use the same structured logging and have very similar operational characteristics.

The vast majority of our repos already have a `bin` directory with the various scripts that engineers use to do their day to day stuff.

My first thought was whether we should globalise these into one big CLI that could work across all our repos.

However I don't think we necessarily need to centralise the implementation. We could just standardise the interface.

Each repository could expose a consistent set of operations for building, testing and validating changes, all the while being responsible for its own implementation.

### A practical example

Every morning I run a Claude skill that generates a health report across our scanners.

It queries Cloud Logging and Cloud Run metrics, looks at the HTTP response codes over a given time period and flags anything that might be worth looking at.

The queries are already scripted. The problem is that those scripts currently live on my machine.

Why shouldn't the rest of the team, and their agents, have access to the same capability?

We could just put all these scripts into one shared, version controlled repository, provide the same parameters and return structured JSON.

My Claude skill would then just be one consumer of that tooling.

Another engineer could use it. Another agent could use it when looking at an incident. A scheduled automation could use it to generate reports.

I think there's a useful platform engineering principle here:

**Build capabilities that are equally consumable by humans, AI agents and automation.**

We don't necessarily need to go right into building an MCP server or an elaborate agent platform. A fairly well designed set of scripts could be quite sufficient.

## H2: Context, memory and task state

Something I've noticed when working with Claude Code is that I find myself reiterating the same context over and over again.

I'll explain how the architecture works, what we've previously tried, how the team works and the conventions we follow.

It's pretty much the same as having a chat with someone who's just joined the team.

H2 introduces two separate capabilities to deal with this.

### Project memory

A huge amount of engineering knowledge exists implicitly within the team.

For instance we have a preference around how verbose our code comments should be, how our commit messages should be, and what should be in a PR.

These aren't necessarily anywhere in the docs. You pick them up in the course of conversations and code reviews.

The problem is that an agent doesn't have that history.

We could capture these conventions in a fairly lightweight version controlled engineering guide that the agents get when they're working in our repos.

I'd be careful about going too big on this really. The last thing I want is to end up with a massive Markdown file full of instructions that gets stuffed into every agent's context window.

I'd also draw the line between things that need to be communicated as instructions and things that can be enforced in a deterministic fashion via tooling.

If a linter can enforce it reliably then why are we asking an LLM to remember it?

### Persistent task state

The other bit of H2 that I quite like is the notion of maintaining a persistent task state.

Imagine an agent looking at intermittent HTTP 500 errors in one of our scanners.

It could maintain a simple Markdown file containing:

- [x] Identify when the errors first occurred.
- [x] Check the most recent Cloud Run deployments.
- [x] Investigate memory and CPU usage.
- [ ] Investigate recent configuration changes.
- [ ] Reproduce the failure.
- [ ] Implement and verify the fix.

It could also record its findings, evidence, hypotheses and decisions.

If the context window fills up, the session terminates or another agent takes over then the investigation doesn't necessarily have to be restarted.

The state exists on its own.

I think there's something very interesting about this from an orgs point of view. We spend a lot of time co-ordinating work and passing knowledge between people. Some of the mechanisms we develop for agents might well be useful in improving the way that humans work together.

## H3: Observability and deterministic verification

H3 is probably the level I find most interesting from a software quality point of view.

The research describes a five-stage workflow:

1. Reproduce.
2. Attribute.
3. Fix.
4. Verify.
5. Report.

The idea is that the agent shouldn't just say "I've fixed it". It should provide evidence that it has in fact fixed it.

A lot of this is already good software engineering practice, just think there's a chance to make it a whole lot more explicit and automated.

### Are our regression tests in fact testing the regression?

Imagine one of our Node.js scanners has a bug such that an empty request results in an HTTP 500 rather than a 400.

An agent looks at the problem, makes the change and writes a regression test.

The CI pipeline has passed. The agent has us the issue is now resolved.

But how do we know that the regression test in fact picks up the pre-existing defect?

It may well be that that test would pass against both the broken and the fixed versions of the app.

Something I'd like to play with is a shared CI workflow which runs the new regression test against two versions of the app.

| Verification | Expected result |
|---|---|
| New regression test against the original code | Fail for the expected reason |
| Same regression test against the proposed fix | Pass |
| Existing test suite against the proposed fix | Pass |

We'd pin the unmodified code to a particular commit so that we could reproduce the results.

The CI pipeline could then publish a verification report directly onto the PR, giving the reviewer evidence that the defect in question had in fact been reproduced and then fixed.

Importantly the evidence would be generated independently of the agent.

The agent could still generate its own explanation, but the CI pipeline would be the definitive source of verification.

Not every bug is amenable to that approach, particularly in the world of complex distributed systems. That said I do think it's an experiment worth running on a fairly simple defect.

What's really interesting is that it would improve our engineering processes irrespective of whether the code was written by humans or by AI.

## What should an AI-native platform team actually be building?

Something I really want to avoid is going down the route of building a massive amount of infrastructure in anticipation of problems we haven't actually come across yet.

The AI ecosystem is moving on a frankly incredible pace. There's always some new framework, some new orchestration tool, some new abstraction that we could introduce.

But do we actually need it?

The research describes the concept of the Missing-Harness Human Intervention Rate (M-HIR) which is a measure of how often humans have to step in because of the lack of harness.

I think we could use that as a mechanism for continually improving our engineering environment.

Whenever an engineer has to step in whilst an agent is working we could ask why.

- Did the agent not have access to a tool?
- Was it just a case of missing architectural context?
- Did it just forget something it had previously established?
- Was it unaware of a team convention?
- Was it in any way unable to verify its own work?

These are potentially problems that the platform team could fix once rather than having every engineer go and fix them individually.

Of course not every human action is undesirable. Architectural judgement, security approvals and the like will still need the human touch. The aim is to remove the need for unnecessary human intervention, not to get rid of human accountability.

## Where I'd like to start

From this research there are three fairly small experiments I'd like to look at with the team.

**H1:** Take the GCP monitoring scripts that are currently on my machine and turn them into a shared engineering capability.

**H2:** Capture some of our unwritten engineering conventions and play around with persistent Markdown task state for longer running agentic workflows.

**H3:** Build a reusable CI workflow which independently verifies the regression tests against both the broken and the fixed versions of the app.

I'd then like to know whether these experiments actually reduce the amount of human intervention, improve the quality of the software and save engineering time.

There's little point in adding in any more complexity if the benefits don't justify the cost of maintaining it.

## Final thoughts

The more I think about AI-native platform engineering the more I wonder if a lot of it is just good platform engineering really, just looked at from a different angle.

Standardised tooling, accessible documentation, shared knowledge, observability, automated testing and short feedback cycles aren't new things at all.

What's changing is that humans are no longer the only consumers of these capabilities.

We now need to think about how an AI agent discovers, understands and operates within the environment we're building.

Perhaps one of the most valuable things a platform engineering team can do in the coming years is make its engineering environment as accessible and deterministic as possible, irrespective of who, or what, is operating within it.

For now, I think there's one principle I'd like to carry forward:

**Build the harness in response to demonstrated friction, not anticipated complexity.**

Start small, measure the impact and evolve from there.
