# CI-CD Overview

CI/CD is an automated process triggered by every GitLab push, and do corresponding integration checks / deployments. It would accelerate the process of feature delivering to customer and ensure code quality.

In addition, CI/CD adds an extra layer of protection to merge requests by preventing changes that could break the main branch from being merged.

## CI

For CI, I would suggest selectively keep some of the stages & unit tests. As this project is developing across several years, its CI pipeline would become huge. Refactoring some of them in later development might be better than keeping them all.

Our CI structure is listed below:

### Structure

Currently, our CI consists of two sections:

- Unit-tests
- Code-quality
- Integration-tests
- License-check
- Docs-check
- Security-scan

Configuration file stored as _.gitlab-ci.yml_ under the root folder.

(Last updated: 18/01/2026)

### Unit-tests

All unit tests are located in the `OffAxis/tests_offaxis` folder. Developers are encouraged to create test cases and files for each feature they implement, as a clear folder structure helps improve maintainability.

It is also recommended to follow the `test_xxx` naming convention for better readability.

**All unit tests must pass for a merge request to complete**

### Code-quality

Code-quality section uses **flake8** library for check. It performs in a way almost identical to VSCode yellow line warnings.

An additional configuration file for flake8 is introduced as _.flake8_ under the root folder (ignoring several modules like last-year artifact code and migration files). The CI config is set to allow warnings existing without blocking a merge.

**Code quality warnings are suggested to be fixed but will not block merges**

Note: We also considered using pylint for code quality checks, but its rules were relatively strict. Given the development workload and the effort required for extensive code improvements, we chose flake8 instead to provide lightweight, basic quality assurance.

### Integration-tests

Integration tests use **pytest** to verify that different components of the system work correctly together, especially when interacting with external services or databases. They are located in the same folder as unit tests, but marked with pytest decorators to distinguish them from normal tests.

Note you need both pytest marker in test files **and** registration in `pytest.ini` (in root folder) to make it runs.

**It is slow and only API-related tests (which actually calls external APIs) should go into this category**

### License-check

License checks use **pip-licenses** to scan project dependencies and report their open-source licenses, helping ensure legal compliance with allowed license types.

### Docs-check

Uses **MkDocs** to build the documentation site in strict mode, which ensures that all documentation files, navigation entries, and links are valid and that the documentation can be successfully generated.

MkDocs automatically turns all markdown files inside `doc/` into a static html website. The navigation flow is configured in `mkdocs.yml` (root folder) and should be configured as docs are added.

### Security-scan

Uses **Bandit** and **pip-audit**: Bandit performs static analysis on the source code to detect common security issues, while pip-audit checks installed dependencies against vulnerability databases to identify known security flaws.

Excluded files configured in `bandit.yaml` (root folder)


## CD

The continuous deployment platform pretty much depends on team choice. As the configurations for different platforms differ hugely, it might be better to leave it for dev teams to choose what they wish to use. Teams may wish to discuss with their customer and coach about this.

For reference, we have used Render (legacy code still in .gitlab-ci.yml) and later switched to Oracel Cloud Service. Most of the free platforms will have limits on volumes / storage, and Render cannot retain media files on redeployment, which eventually made us switch to OCS. If people don't mind deleting the database and re-populate every time, then it could still be a choice. The detailed CD set-up will not be discussed here.

The feature of periodically payout artists must be running on a Linux virtual machine (with its current set-up). Otherwise it must be triggered manually.

Our CD structure is listed as below:

### Platforms Used

Currently, the virtual machine and database servers are separate.

* Docker registry (Docker's official registry for storing images)
* Oracle Cloud Service (Virtual Machine)
* ~~Render (virtual machine, the place where the service actually runs)~~
* Supabase (PostgreSQL database server)

**All of the platforms mentioned above are free (with limited volume / performance)**

### Structure

The continuous deployment has 2 stages, as specified in _.gitlab-ci.yml_ :

- build_and_push_image
- deploy_oracle_vm
- ~~deploy_render~~

### build_and_push_image

The build process uses **Kaniko**, a lightweight Docker image build tool. Unlike Docker, which requires higher privileges to run, Kaniko can build images without privileged access, which is required because the university GitLab environment does not allow it.

Since university GitLab registry cannot be recognized by Render, Docker registry was introduced into the structure. Although we later abandoned Render, the approach is transplantable to Oracle and is still in use.

Kaniko builds the image by taking a snapshot of the source code and then pushes the resulting image to a Docker registry specified through CI/CD variables in GitLab (configured under _Settings → CI/CD → Variables_). The registry is currently set to Lawrence’s repository.

### deploy_oracle_vm

After the _build_and_push_image_ stage completes, GitLab CI connects to the Virtual Machine using ssh, and run the configured script _deploy.sh_ to do the re-deployment. (This script is on Virtual Machine and is not stored in repository)

The Virtual Machine set-up related detail will not be described in this wiki. It roughly contains setting up public and private network, connecting VM instance and adding configuration files.

### deploy_render (Old, not in use since 28/01)

After the _build_and_push_image_ stage completes, a webhook (configured via GitLab CI/CD variables) is triggered to notify Render. Render then pulls the latest image from the registry and performs a redeployment of the service.

## GitLab CI/CD Config

There's a tab in GitLab under settings section called CI/CD. You will use it when configuring CI. The most useful one is the Variable section, which is used to store environment variables for CI/CD use. For reference, we had the following:

 - DOCKERHUB_TOKEN
 - DOCKERHUB_USERNAME
 - RENDER_DEPLOY_HOOK
 - SSH_PRIVATE_KEY
 - VM_HOST
 - VM_SSH_PORT
 - VM_USER

The variables used pretty much depend on the CI/CD config you're using. So no further suggestions could be given on this.
