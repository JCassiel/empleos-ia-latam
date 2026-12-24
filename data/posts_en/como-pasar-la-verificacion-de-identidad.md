---
title: "Identity Verification for AI Jobs: What to Have Ready"
slug: "como-pasar-la-verificacion-de-identidad"
description: "What identity verification is (Persona, official document, SMS), which platforms ask for it, and how to prepare so you do not get stuck mid-signup."
date: 2026-12-01
author: Cassiel
platform: null
tags: ["verification", "identity", "guide"]
image: "como-pasar-la-verificacion-de-identidad.jpg"
image_alt: "Fingerprints over an official document"
image_credit: "cottonbro studio / Pexels"
deck: "Gathering the right document and checking your details saves you from retrying blindly."
key_points: ["Check which documents your platform accepts.", "Make sure your account details match your ID.", "If verification fails, find out why before retrying."]
---

Almost every AI training platform asks you to verify who you are before letting you work. It is not distrust of you: it is how they prevent duplicate accounts, bots and people getting paid for work they did not do. The problem is that if verification fails, some platforms lock your account and fixing it is slow. This guide explains what they will ask for, on which platforms, and how to do it right the first time.

## What they ask for, by platform

| Platform | What it asks for |
|---|---|
| Alignerr | Identity verification with Persona (document + selfie) |
| RemoExperts | Identity verification with Persona, after its entry exam |
| Terac | SMS verification and signing a contract before starting |
| OneForma | Email verification |
| Mercor | No identity verification for one-click applications |

Persona is an external service several platforms use: it asks for a photo of your official document and a selfie, and checks that you are the same person. The platform is not the one deciding: it is Persona's automatic system that approves or rejects.

## Before you start: have this ready

- **A valid official document.** INE or passport. Have both at hand in case the first one fails.
- **The same name everywhere.** The name on your document has to match exactly the one on your profile, your email and your payment method. A missing or extra middle name or last name is grounds for rejection.
- **Good light and a neutral background.** Do it during the day, in front of a plain wall, no cap or dark glasses.
- **A sharp photo of the document.** No glare, no shadows, all four corners visible. Do not photograph a photo or a screen: use the physical document.
- **A phone with SMS active.** Terac verifies by SMS before letting you move forward; if your number does not receive messages, signup stalls there.

## If verification fails, do not keep trying blindly

It happened to me at Aligned Labs: the automatic review could not complete verification with my voter ID card and the account was locked. The page says to contact support, and that is what you have to do: write to them, explain which document you used and ask for a manual review. What you should not do is create another account to try again: that can get you shut out for good.

If the system rejects your document, first try the other document (if you used your INE, try your passport, or the other way around), with better light and the document lying flat. If the second attempt fails too, write to support with a screenshot of the error.

## Checklist before verifying

- **Document valid and undamaged.** If your INE is expired or broken, get a new one before you start.
- **Identical name on profile, document and payment.** Check accents and middle names.
- **Natural light, plain background, no cap or glasses.**
- **Physical document, not a photo of a photo or a screen.**
- **If it fails twice, go to support.** Do not create another account.

Verification is a formality, not an interview: with the right document and a decent photo, it is approved in minutes. Where most people get stuck is the basics: a name that differs from the profile, or a photo of the document with glare. Check before you submit and you save yourself weeks of waiting.

## Sources

- Alignerr (identity verification with Persona) and RemoExperts (Persona after the exam): site data, `data/platforms.json`.
- Terac (SMS and contract): site data, `data/platforms.json`.
- Aligned Labs experience (automatic verification not completed with voter ID card, account locked, contact with support): personal experience.
