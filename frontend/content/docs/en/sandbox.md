---
title: Sandbox
description: Isolated execution for agent tools and side effects.
---

# Sandbox

The sandbox is where DeerFlow runs tools that have real side effects—shell, filesystem, network—without treating the host as the default environment.

## Goals

- Contain risky operations
- Make tool I/O inspectable in the thread
- Give operators a clear blast radius

## Typical uses

- Running scripts against a checkout
- Generating artifacts for download
- Calling internal CLIs behind a permission boundary

## Stub status

Sandbox policy and runtime details depend on your backend. Use this page as the docs entry point while the execution layer lands.
