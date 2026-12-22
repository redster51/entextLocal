# Releasing EnText for macOS

Use **Actions → Release → Run workflow** in the repository that should own the release. GitHub builds both Apple Silicon and Intel packages. You can start the release from any OS.

**Preview only is off by default.** Enable it to test the next version without pushing a commit, creating a tag or publishing a release. Ordinary pushes only build and test the current version.

## 1. Choose the code to release

Merge the intended changes into the target branch first. Check its latest commit and [VERSION](VERSION) before you start. The version is shared by the Qt app on all platforms. This workflow publishes macOS packages only.

| Repository | Select in **Run workflow** | Branch that receives the version commit |
| --- | --- | --- |
| Fork | Leave the default branch selected, or select `qt-macos` | `qt-macos` in the fork |
| Upstream while Qt lives on `qt` | `qt` | `qt` |
| Upstream after Qt moves to `main` | `main` | `main` |

In the fork, a run labeled `main` can still build `qt-macos`. Check the **Prepare version** summary for the actual source branch and proposed version.

## 2. Choose the version increment

Choose one increment. The workflow [calculates the next version](.github/scripts/version.py) from `VERSION`. Leave `VERSION` and `macos.spec` unchanged and let the workflow create the tag at publication.

| Version increment | Use for | Example from `0.1.0` |
| --- | --- | --- |
| **Patch** | Bug fixes | `0.1.1` |
| **Minor** | Backward-compatible features | `0.2.0` |
| **Major** | Breaking changes | `1.0.0` |

## 3. Preview or publish

1. Open **Actions → Release → Run workflow**. Select the branch and **Version increment**.
2. For a preview, check **Preview only**. To publish, leave it unchecked. Click **Run workflow**.
3. Check that **Build and test arm64** and **Build and test x86_64** both pass. Each runner installs its ZIP in a temporary home, checks the signature, version, resources and saved session, then launches the app.
4. Check the final **Preview** or **Publish** job. Both verify the archives, branch tip, existing tags and latest stable Mac version.

**To try a preview**, download `macos-arm64` or `macos-x86_64` from the run's **Artifacts** section within seven days. Unpack the artifact, extract the `EnText-macOS-*.zip` inside it and follow the [offline install instructions](README.md#install-on-macos). Use a test account if you want to keep your installed copy intact.

**To publish after a preview**, check the branch and version again. Start a fresh run with the same increment and **Preview only** unchecked. GitHub rebuilds from the current branch tip.

**During publication**, the workflow pushes the tested commit named `Release X.Y.Z`, which changes only `VERSION`. It then creates the GitHub release tagged `macos-vX.Y.Z` at that commit.

## 4. Verify the release

- Confirm the target branch contains the version commit and the tag points to it.
- In **Releases**, open the matching `macos-vX.Y.Z` tag. The repository-wide **Latest** label may belong to another platform.
- Check for all five assets — `EnText-macOS-arm64.zip`, `EnText-macOS-x86_64.zip`, `EnText-source.zip`, `SHA256SUMS` and `get-macos.sh`. To verify the downloads on macOS, run `shasum -a 256 -c SHA256SUMS` in the folder containing the three ZIPs and the checksum file.
- Check that the install command in the release notes points to the publishing repository. The [installer](get-macos.sh) selects its highest stable Mac version. Use the matching ZIP to install a specific version.

## Recover a failed run

| What happened | What to do |
| --- | --- |
| A runner was unavailable or a build failed transiently after **Prepare version** passed | In the same run, choose **Re-run jobs** → [**Re-run failed jobs**](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs). This reuses the proposed commit. Re-running all jobs would repeat version preparation, which the workflow blocks. |
| Version preparation failed, the branch advanced or the code needs a fix | Resolve the issue, check the current `VERSION` and start a fresh run. |
| Publication failed after the version commit reached the branch | Inspect the branch tip, tags, drafts and release assets first. If the tested commit is still at the tip and no tag or draft exists, retry only the failed publish job. A fresh run would increment the version again. |
| The tag or a draft already exists | Compare it with the tested commit and check the uploaded assets. Resolve any partial publication before retrying. The workflow refuses to overwrite an existing tag. |

## Set up another repository

Keep the [Release workflow](.github/workflows/macos.yml) on the default branch so GitHub displays [Run workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow). The Qt branch needs the same workflow, the [release scripts](.github/scripts), `VERSION` and the app sources. Enable Actions and use an account with write access. Repository rules must allow the built-in `GITHUB_TOKEN` to push the version commit and create tags and releases. No personal token is required.

Merging the files leaves existing releases and tags in the original repository. After the first release in the new repository, share its install command. Older commands continue to follow their original repository.
