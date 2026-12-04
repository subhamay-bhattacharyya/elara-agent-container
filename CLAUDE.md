# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a **CloudFormation repository** for the Elara agent container infrastructure. The root stack in `cloudformation/template.yaml` creates an ECR repository for the agent image through a nested stack whose template lives in S3.

**Key characteristics:**

- Root stack template with a nested stack (`AWS::CloudFormation::Stack`) referenced via `TemplateURL`
- Nested templates are stored in an S3 bucket named by the `NestedStacksS3BucketName` parameter, not in this repo
- KMS encryption is configurable through the `KmsKey` parameter
- Deployments are manual (`workflow_dispatch`); push and PR triggers are commented out in `ci.yaml`
- AWS OIDC authentication for GitHub Actions deployments

## Project Structure

```text
cloudformation/
├── template.yaml          # Root CloudFormation template (agent-core stack)
├── parameters.json        # Parameter values for the root stack
└── stack-config.json      # Stack name, template file and parameter file for the workflows

.env/
└── environments.yaml      # GitHub environments (ci, devl) mapped to AWS accounts; regions

.github/workflows/
├── ci.yaml                # Load-config and CI build (manual)
├── deploy.yaml            # Deploys the root stack
├── delete.yaml            # Deletes the root stack (requires typing the stack name)
├── build-push-ecr-test.yaml # Builds and pushes the agent image to ECR
├── setup-environments.yaml  # Sets up GitHub/AWS environments
├── create-branch.yaml     # Creates feature branches when issues are assigned
├── notify.yaml            # Slack notification for new PRs and issues
└── claude*.yaml           # Claude Code review and @claude automation

.devcontainer/
└── devcontainer.json      # Dev container setup (Node.js 20)

README.md                  # Repository documentation
CHANGELOG.md               # Historical changelog (from a prior release process)
PROGRESS.md                # Project progress tracker
```

## Key Architecture

### Root Stack and Nested Template

- `cloudformation/template.yaml` declares the `ECRRepository` nested stack
- `TemplateURL` points to `cfn-nested-aws-ecr-repository/template.yaml` in the bucket named by `NestedStacksS3BucketName`
- The nested stack receives `ProjectName`, `RepositoryBaseName` (`agent-core`), `KmsKeyArn` (`alias/${KmsKey}`) and `CiSuffix`
- Outputs (`ECRRepositoryName`, `ECRRepositoryNameArn`, `ECRRepositoryUri`) are read with `!GetAtt ECRRepository.Outputs.<Key>`

### Parameters

| Parameter | Default | Notes |
| --------- | ------- | ----- |
| `NestedStacksS3BucketName` | Templates bucket | Must be readable by the deploying principal |
| `ProjectName` | `elara` | Resource prefix |
| `KmsKey` | `SB-KMS` | Key name, alias, or ARN; empty for no KMS encryption |
| `CiSuffix` | `""` | Suffix for CI/ephemeral deployments |

`parameters.json` may only contain keys defined in `template.yaml`. CloudFormation rejects unknown keys at deploy time, so remove the key from `parameters.json` whenever you remove a parameter from the template.

## Key Files

### `cloudformation/template.yaml`

- **Purpose:** Root stack for the agent-core container infrastructure
- **Resources:** `ECRRepository` (nested stack, `DeletionPolicy: Delete`, `UpdateReplacePolicy: Delete`)
- **Outputs:** ECR repository name, ARN and URI
- **Metadata:** `AWS::CloudFormation::Interface` parameter groups and labels for the console

### `cloudformation/stack-config.json`

Stack name (`elara-agent-container-stack`), template file and parameter file. The deploy, CI and delete workflows read this file, so changing these paths changes what the workflows deploy.

### `.github/workflows/deploy.yaml`

Manual deploy. Loads `stack-config.json` and calls the reusable `cfn-deploy-wf` workflow with the template and parameter file.

### `.github/workflows/delete.yaml`

Manual delete. The `confirm-stack-name` input must match the stack name in `stack-config.json`.

### `.github/workflows/ci.yaml`

Manual trigger only. The `push` and `pull_request` triggers are commented out. Enable them deliberately; they are not active today.

## Testing & Validation

```bash
aws cloudformation validate-template --template-body file://cloudformation/template.yaml
```

Manual deployment (`--parameter-overrides` takes `Key=Value` pairs, not a file):

```bash
aws cloudformation deploy \
  --template-file cloudformation/template.yaml \
  --stack-name elara-agent-container-stack \
  --parameter-overrides ProjectName=elara KmsKey=SB-KMS \
  --region us-east-1
```

Validate after each template change. Note that `validate-template` does not check parameter keys in `parameters.json`; verify those by hand.

## When Modifying the Template

1. **Edit `cloudformation/template.yaml`**
2. **Remove or add matching keys in `cloudformation/parameters.json`.** Unknown keys fail the deploy.
3. **Keep `Metadata` in sync.** Remove deleted parameters from `ParameterGroups` and `ParameterLabels`.
4. **Check that every `!Ref` and `!GetAtt` still resolves** to a remaining resource, parameter or output.
5. **Validate** with `aws cloudformation validate-template`.
6. **Warn about data loss.** Removing a nested stack deletes what it created on the next update. Check the resource's contents first.

## AWS Credentials & Environment Variables

GitHub environment variables used by the workflows in the `ci` environment:

- `AWS_REGION`: CloudFormation deployment region
- `AWS_ACCOUNT_ID`: AWS account to deploy into
- `OIDC_ROLE_NAME`: IAM role name for OIDC trust (`arn:aws:iam::{ACCOUNT_ID}:role/{ROLE_NAME}`)

**OIDC setup:** Workflows authenticate with AWS OIDC, so the GitHub OIDC provider must trust the role.

## Commit Convention

Use conventional commits:

```bash
npx cz commit
```

Common types: `feat:`, `fix:`, `chore:`, `docs:`.

Semantic release is no longer configured (see commit `8e665f0`). Commit types do not trigger version bumps or releases.

## Branch Naming

Feature branches follow `{type}/CFN-{issue-number}-{slug}` (e.g., `feature/CFN-42-add-encryption`). The `create-branch.yaml` workflow creates these from assigned issues.
