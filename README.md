# Elara Customer Support AI Agent Container

<!-- Row 1: Status - Most Important -->
[![Release](https://img.shields.io/github/v/release/subhamay-bhattacharyya/elara-agent-container?label=Release)](https://github.com/subhamay-bhattacharyya/elara-agent-container/releases)&nbsp;[![Release Workflow](https://github.com/subhamay-bhattacharyya/elara-agent-container/actions/workflows/ci.yaml/badge.svg)](https://github.com/subhamay-bhattacharyya/elara-agent-container/actions/workflows/release.yaml)&nbsp;[![Issues](https://img.shields.io/github/issues/subhamay-bhattacharyya/elara-agent-container)](https://github.com/subhamay-bhattacharyya/elara-agent-container/issues)&nbsp;[![Last Commit](https://img.shields.io/github/last-commit/subhamay-bhattacharyya/elara-agent-container)](https://github.com/subhamay-bhattacharyya/elara-agent-container/commits)

<!-- Row 2: Code Quality -->
[![Top Language](https://img.shields.io/badge/Languages-Python%20%7C%20YAML-blue)](https://github.com/subhamay-bhattacharyya/elara-agent-container)&nbsp;[![Commits](https://img.shields.io/github/commit-activity/t/subhamay-bhattacharyya/elara-agent-container)](https://github.com/subhamay-bhattacharyya/elara-agent-container/commits)

<!-- Row 3: Tech Stack -->
[![CloudFormation](https://img.shields.io/badge/CloudFormation-IaC-orange?logo=amazonaws&logoColor=white)](https://aws.amazon.com/cloudformation/)&nbsp;[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-D97757?logo=anthropic&logoColor=white)](https://claude.ai/)

<!-- Row 4: Repository Info -->
[![Files](https://img.shields.io/github/directory-file-count/subhamay-bhattacharyya/elara-agent-container)](https://github.com/subhamay-bhattacharyya/elara-agent-container)&nbsp;[![Repo Size](https://img.shields.io/github/repo-size/subhamay-bhattacharyya/elara-agent-container)](https://github.com/subhamay-bhattacharyya/elara-agent-container)&nbsp;[![Release Date](https://img.shields.io/github/release-date/subhamay-bhattacharyya/elara-agent-container)](https://github.com/subhamay-bhattacharyya/elara-agent-container/releases)

<!-- Row 5: Custom Metrics -->
[![Custom Endpoint](https://img.shields.io/endpoint?url=https://gist.githubusercontent.com/bsubhamay/4e04d93210734804e06940d00ed07008/raw/elara-agent-container.json)](https://gist.github.com/subhamay-bhattacharyya/4e04d93210734804e06940d00ed07008)

---

Infrastructure for the Elara customer support AI agent container. The repository contains a root CloudFormation stack that provisions the container registry (ECR) for the agent image, using a nested stack template hosted in S3.

## Repository Layout

```text
cloudformation/
├── template.yaml          # Root CloudFormation template (agent-core stack)
├── parameters.json        # Parameter values passed to the root stack at deploy time
└── stack-config.json      # Stack name, template file and parameter file used by the workflows

.env/
└── environments.yaml      # Maps GitHub environments (ci, devl) to AWS accounts and regions

.github/workflows/
├── ci.yaml                # Load-config and CI build workflow (manual trigger)
├── deploy.yaml            # Deploys the root stack to a selected environment
├── delete.yaml            # Deletes the root stack (requires typing the stack name)
├── build-push-ecr-test.yaml # Builds and pushes the agent image to ECR
├── setup-environments.yaml  # Sets up GitHub/AWS environments
├── create-branch.yaml     # Creates a feature branch when an issue is assigned
├── notify.yaml            # Slack notification on new PRs and issues
└── claude*.yaml           # Claude Code review and @claude automation
```

## Root Stack: `cloudformation/template.yaml`

The root stack creates:

- **ECR repository** (`ECRRepository`): a nested stack that creates the `agent-core` repository, encrypted with the configured KMS key.

### Nested Template

The nested template is not in this repository. It is fetched at deploy time from the templates bucket named by `NestedStacksS3BucketName`:

| Nested stack | Template key in the templates bucket |
| ------------ | ------------------------------------ |
| `ECRRepository` | `cfn-nested-aws-ecr-repository/template.yaml` |

The templates bucket must be readable by the principal that deploys the stack.

### Parameters

| Parameter | Type | Default | Description |
| --------- | ---- | ------- | ----------- |
| `NestedStacksS3BucketName` | String | Templates bucket name | S3 bucket that stores the nested templates (3–63 chars, lowercase, digits, `.` and `-`) |
| `ProjectName` | String | `elara` | Project name used as a resource prefix (lowercase, digits, hyphens; max 20 chars) |
| `KmsKey` | String | `SB-KMS` | KMS key for encryption. Accepts a key name (`my-key`, converted to `alias/my-key`), an alias (`alias/my-key`), or a key ARN. Leave empty for no KMS encryption |
| `CiSuffix` | String | `""` | Optional suffix for CI/ephemeral deployments |

### Outputs

| Output | Description |
| ------ | ----------- |
| `ECRRepositoryName` | Name of the ECR repository |
| `ECRRepositoryNameArn` | ARN of the ECR repository |
| `ECRRepositoryUri` | URI of the ECR repository (used to push images) |

## Deployment

### Configuration Files

- `cloudformation/stack-config.json` sets the stack name (`elara-agent-container-stack`), the template file, and the parameter file. The deploy, CI and delete workflows read it.
- `cloudformation/parameters.json` holds parameter values for the root stack:

  ```json
  {
    "KmsKey": "SB-KMS",
    "ProjectName": "elara",
    "CiSuffix": ""
  }
  ```

  Only keys that exist in `template.yaml` may appear here. CloudFormation rejects unknown parameter keys.

### Workflows

| Workflow | Trigger | Purpose |
| -------- | ------- | ------- |
| Deploy Stack (`deploy.yaml`) | Manual (`workflow_dispatch`), pick an environment | Deploys the root stack |
| Delete Stack (`delete.yaml`) | Manual, pick an environment and type the stack name to confirm | Deletes the root stack |
| CI Build Workflow (`ci.yaml`) | Manual. Push and pull request triggers are commented out | Loads stack config |
| Build and Push to ECR (`build-push-ecr-test.yaml`) | Manual, pick an environment | Builds the agent image and pushes it to the ECR repository |

### Manual Deployment

`aws cloudformation deploy` takes `--parameter-overrides` as `Key=Value` pairs, not a JSON file. Pass the values from `parameters.json` this way (`CiSuffix` defaults to empty, so it can be omitted):

```bash
aws cloudformation deploy \
  --template-file cloudformation/template.yaml \
  --stack-name elara-agent-container-stack \
  --parameter-overrides ProjectName=elara KmsKey=SB-KMS \
  --region us-east-1
```

The deploy workflow passes `parameters.json` through its reusable workflow, so the JSON file is used there.

### Validation

```bash
aws cloudformation validate-template --template-body file://cloudformation/template.yaml
```

## Notes

- Deleting or replacing the nested stacks uses `DeletionPolicy: Delete`. Removing a resource from the template deletes it on the next stack update.
- Nothing in this repository runs automatically on push. Deployments are manual.

## License

MIT
