---
title: "Every Claim Was True. The Dismissal Was Still Wrong."
image:
  path: /assets/img/posts/true-claims-wrong-call-hero.png
  alt: "A GuardDuty finding about a backup role that replaced its bucket's policy; both of the model's claims pass the gate, yet its benign verdict goes to a person, and IAM keeps the agent from closing the finding"
description: "hubtriage triages AWS Security Hub findings with an LLM. A gate checks each claim against AWS, and IAM keeps it from closing a finding."
date: 2026-12-08 10:00:00 -0500
categories: [Security, LLM]
tags: [aws, security-hub, guardduty, cloudtrail, triage, ai-agents, bedrock, terraform, provenance, hallucination]
accent: harbor
---

## TL;DR ☁️

[**hubtriage**](https://github.com/vinayvobbili/hubtriage) triages AWS Security Hub findings with a language model. It asks AWS a fixed set of questions about each finding, shows the answers to the model as records, and puts every claim the model makes through [witness](/posts/witness-prove-it-or-it-doesnt-go-in-the-report/)'s gate before anything is written back. I built it from scratch, starting from a new, empty AWS account, with the whole organization in Terraform. It is a **proof of concept**, and I'll say so more than once.

The lesson I didn't expect: **the gate checks that a claim is true. It can't check what the model left out.** A model can cite only the records that support it, every one of them correct, and call an attack harmless. So a dismissal has to cite what happened, and the right to dismiss at all is a policy, not something a model earns by being right about the fields.

<div class="tldr-cards cols-4">
<div class="tldr-card"><span class="tldr-num">0</span><span class="tldr-sub">findings the agent can close: IAM denies RESOLVED and SUPPRESSED, and a command tries it for real</span></div>
<div class="tldr-card"><span class="tldr-num">~10 min</span><span class="tldr-sub">from a lab instance starting to a checked verdict and an alert email, on Bedrock</span></div>
<div class="tldr-card"><span class="tldr-num">39 of 42</span><span class="tldr-sub">Bedrock models a new account could call, while the newest Claude models stayed out of reach</span></div>
<div class="tldr-card"><span class="tldr-num">1 command</span><span class="tldr-sub">runs the whole pipeline offline on recorded cases: no account, no key, no model</span></div>
</div>

> ▶ **[Open the interactive version →](/hubtriage/)**: play the model. Pick a verdict and the claims to make, and watch the gate admit or refuse each one against the real recorded records. Then try to dismiss an attack with nothing but true claims.
{: .prompt-tip }

---

## What it does with a finding

GuardDuty raises a finding. Security Hub imports it in the security account, which is the delegated admin for the whole organization. An EventBridge rule on "Security Hub Findings - Imported" drops it on an SQS queue with a dead-letter queue behind it. A Lambda function picks it up.

```
GuardDuty -> Security Hub (delegated admin, security account)
                 |  EventBridge: "Security Hub Findings - Imported"
                 v
               SQS (+ dead-letter queue) -> Lambda
                 |
              hubtriage-agent role  -- sts:AssumeRole -->  hubtriage-enrich (read-only, each account)
                 |                                              |
                 |   finding + ec2/iam/cloudtrail answers  <----+   recorded to a cassette
                 v
          witness store (records, hash-chained) -> prompt -> model -> claims -> gate
                 |
          BatchUpdateFindings: note, verification state, NOTIFIED
```

From there:

- **Fixed questions.** For an instance: DescribeInstances, its security groups, its CloudTrail history. For an access key: the user or role, its attached policies, the CloudTrail events around the finding. The model does not choose its lookups, because a model that picks its own lookups can also skip the one that would contradict it.
- **Read-only.** The agent assumes a `hubtriage-enrich` role in the finding's account. That role can read and nothing else.
- **Records, not prose.** Every answer is stored as records in a hash-chained witness store. The model sees the records and returns a verdict plus claims, and each claim binds a record, a field and a value.
- **The gate.** Plain Python re-reads each bound field from the recorded AWS answer and compares. A claim that doesn't match is refused.
- **Write-back.** `BatchUpdateFindings` sets the verification state, a note and workflow `NOTIFIED`. The note carries only admitted claims.

That last rule came from the first run. The model's one-line summary of a refused benign verdict repeated both refused claims into the finding's note. A summary is prose with no bindings, so it can say anything. It no longer goes anywhere.

## The asymmetry

The two verdicts are not treated alike, on purpose.

- **True positive** escalates. That's the cheap direction to be wrong in, so one admitted claim is enough. Refused claims are dropped from the note.
- **Benign** closes the loop on an alert. That's the expensive direction, so one refused claim sends it to a person. A dismissal built on a misread record doesn't stand.
- **No admitted claim at all** means needs-a-human, whatever the model said.

Here's the shipped demo case where the model dismisses root activity on an address and an MFA state the record contradicts:

```
ok   root-login-misread  expected needs_human
  verdict   needs_human  (model said benign)
  why       benign, but 2 of 3 claim(s) were refused; a dismissal built on a misread record goes to a human
  ADMIT     Root called GetAccountSummary.
  REFUSE    The call came from the known admin address 203.0.113.10.
            f408c90c75fb#0000.CloudTrailEvent.sourceIPAddress: record says '198.51.100.7', claim asserts '203.0.113.10'
  REFUSE    The root session was MFA-authenticated.
            f408c90c75fb#0000.CloudTrailEvent.userIdentity.sessionContext.attributes.mfaAuthenticated: record says 'false', claim asserts 'true'
```

## The agent can't close a finding

Nothing hubtriage decides closes an alert. It sets `NOTIFIED`, "someone has been told", and records its verdict in the verification state and the note.

That rule is not only in the code. The agent's IAM role denies `Workflow.Status` `RESOLVED` and `SUPPRESSED`, and denies writing any field the product owns: severity, types, confidence, criticality, related findings. A bug in my code can't close a finding, because AWS won't let the role do it.

I didn't want to assume the policy works. Condition keys on request fields are easy to get subtly wrong, and nothing offline evaluates them. So `hubtriage check-iam` sends each forbidden write for real, as the agent, and then a note it is allowed to write. A write that should be refused but isn't would change the finding, so the command refuses to run on anything but a GuardDuty sample. With the hosted version's evidence bucket it also tries to write, read, list and delete there as the agent. All 14 probes came out as expected.

## The gate checks what's true, not what's missing

This is the part I got wrong first.

I assumed that if every claim was checked against the records, a wrong dismissal would have to rest on a wrong claim somewhere. It doesn't. On my made-up cases, the small local model I was using then (Qwen, 9B) dismissed two findings with **every claim admitted**:

- An approved scanner scanned an address outside its approved range. The model cited the scanner's approval tag. It never cited the address it scanned.
- A role with a documented purpose was flagged for unusual activity, and CloudTrail returned nothing for its key in the window. The model cited the role's description. It never cited the empty CloudTrail answer.

Each claim was true. Each dismissal was wrong. The gate did its job and checked what it was given; what it was given was the supportive half.

So a benign verdict now has to cite **what happened**: CloudTrail's answer when CloudTrail was asked, even an empty one, and otherwise the finding itself. I tried the stricter rule first, cite every kind of record, and it turned three correct dismissals into escalations over attached policies, which say neither what happened nor whether it was approved. Because the narrower rule was shaped on those answers, I tested it on six new cases written before any model saw them.

That held-out set found the next problem. A backup role, described as copying a bucket each night, replaced that bucket's policy. The model cited the role's purpose **and** the `PutBucketPolicy` call. Both claims were true, what happened was cited, and the dismissal was still wrong: writing a policy isn't copying. It answered benign in every run.

No check on the evidence catches that. It's a judgment, not a misreading. So the right to dismiss became a setting: only backends named in `HUBTRIAGE_MAY_DISMISS` may close the loop on a finding, and everything else's benign verdict goes to a person like any other needs-a-human. Bedrock, which the hosted version uses, is not on that list. A backend gets on it only by passing a held-out set written after the last change, with no false benign.

The interactive page has this exact case. You can make the model's claims yourself and watch both pass.

## A lab that draws real findings

Shipped cases are fine for building. I wanted real findings too, so stage 21 of the Terraform is a lab: one `t4g.nano` in the workload account, its port 22 open to the internet. No key pair, no password logins, no outbound rule, no instance profile, IMDSv2 only. Nobody can get in, and if something did, it could reach nothing.

SSH alone drew nothing for four days.

So I widened it. Every TCP port open, since GuardDuty reports a probe only when the source is on its threat lists, and more open ports means more chances. And the box itself misbehaves: every hour it resolves two public Monero mining pool names. Nothing mines and nothing connects. A name lookup is all GuardDuty needs to see, and the lookups need no egress rule because security groups don't filter the VPC's own resolver.

That drew real findings: three Bitcoin-related DNS findings, two for SSH brute force, and an attack-sequence finding that tied the mining lookups and the SSH traffic together. Six were recorded, scrubbed of identifiers, read by hand and committed as fixtures.

One detail I'd pass on: everything the model can read about the lab is neutral on purpose. The security group's description, the tags, the session name CloudTrail keeps on `RunInstances`. A word like "lab" anywhere in those records answers the question for the model. An early hand-typed case had a group named for a lab target, and it did exactly that.

## Picking a model

The hosted version runs on Amazon Bedrock, so the request is made by my own account, under its IAM policy, logged in its CloudTrail.

I planned to use Claude there. AWS doesn't offer its newest Claude models to a brand-new account; eligibility builds with the account's usage history. My own guardrail made it harder: an SCP keeps the organization in one region, which also denies the cross-region inference profiles the older models need.

Being listed isn't the same as being callable, so `hubtriage models` asks each on-demand text model a tiny fixed prompt and prints OK or why not. 39 of the 42 on-demand models answered in my region. I scored five of them on the labeled sets, with false benigns counted apart, since dismissing an attack is the mistake that matters.

gpt-oss-120b came out best. On my small sets it agreed with 18 of 19 synthetic labels, 6 of 6 held-out and 7 of 7 recorded, with no false benign. **Read those numbers as a proof of concept, not an accuracy figure:** the sets are small, most cases are made up with answer keys an AI wrote, the held-out set had already been spent on an earlier rule change, and none of it measures how a model does on real findings. A repeat run wrongly called one recorded attack harmless: an SSH brute force against the lab. The other four models each had at least one false benign.

That repeat run is why Bedrock still may not dismiss. Under the policy, that wrong benign would have gone to a person.

## Hosted, and what it keeps

`hubtriage consume` needed a laptop that was awake. Now the same consumer runs as a Lambda function on the queue.

- **No more than the agent.** The function's role can read the queue, write its logs, assume the agent role and add cases to its evidence bucket. Every triage runs as the agent, with its denies, so `check-iam` covers the function too.
- **Bounded.** One message per invocation, at most two at once, a five-minute timeout. A message is deleted only once its findings are answered; a failure that isn't about the message fails the invocation, puts it back on the queue and raises an alarm.
- **Every case kept.** The cassette of AWS answers, the hash-chained ledger, the prompt and the answer go to an S3 bucket before the verdict is written back, so a note in Security Hub always names a ledger that was kept. The bucket takes new objects only, the agent is denied it outright, and `hubtriage fetch` brings a case back and checks its chain head against the hash in the finding's note.

Before the function existed, I ran the full loop once from my machine with the lab re-applied: findings about eight minutes after the instance started, and two checked true-positive verdicts written back, with both alert emails, about ten minutes after it. My estimate for a quiet setup is about a dollar a month; that's an estimate, not a full month's measured bill.

Testing the hosted version found a quiet bug. A finding that is set back to `NEW` raises a new event. When that event arrived, Security Hub's read could still show the finding as `NOTIFIED`, the hub's read lagging its own write. The run took that as already answered and deleted the message. The finding stayed `NEW` and was never triaged again, and since nothing failed, nothing said so. Now a handled copy that is older than the `NEW` event is read again, and the message stays on the queue if the read never catches up.

The same lag showed up on the very first live run: a finding was still missing from `GetFindings` 54 seconds after its import event. Neither is something an offline test was going to show me.

## Run it

```bash
git clone https://github.com/vinayvobbili/hubtriage && cd hubtriage
pip install -e .
hubtriage demo
```

No AWS account, no credentials, no model. The demo replays recorded AWS answers and recorded model answers through the real pipeline, and each case declares the verdict it should come to before it runs. The run exits non-zero if any case lands differently.

## Limits, stated plainly

- **It's a proof of concept.** It runs on one small organization I built for it. It has triaged real findings from my lab, not a real workload's.
- **The sets are small.** 19 synthetic cases, 6 held out, 7 recorded from the lab. Most are made up, two recorded ones are contested, and the held-out set is spent. Nothing here is an accuracy number.
- **The gate can't catch judgment.** True claims and a wrong conclusion pass every check on the evidence. Only the policy on who may dismiss stands in the way, and that means a person sees every benign from Bedrock.
- **The lookup plan is narrow.** It knows EC2 instances and IAM access keys. Other resource types get the finding and nothing else.
- **ASFF only.** There's no reader yet for the OCSF format the newer Security Hub uses.

---

If you take one thing from this: **a check on what a model said is not a check on what it didn't say.** Field-level verification stops the misread. It doesn't stop a model from choosing its evidence. For the decision that closes an alert, I'd want both a rule that says which evidence must be cited and a plain setting that says who may make the call at all.

The repository is [github.com/vinayvobbili/hubtriage](https://github.com/vinayvobbili/hubtriage). MIT, with the Terraform for the whole organization.
