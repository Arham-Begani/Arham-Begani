# HF Agents Course Unit 4 agent (patch for my private Space)

`unit4-agent.patch` is the single change to apply to the Space
`Arham12/agents-course-unit4`. It was made against the course starter template
(`agents-course/Final_Assignment_Template`, commit `81917a3`).

`space/` holds the same files after the patch is applied, for reading on GitHub.
The Space's own `README.md` (its metadata header) is not changed by the patch.

Apply on your machine (after `hf auth login` in your own terminal):

    git clone https://huggingface.co/spaces/Arham12/agents-course-unit4
    cd agents-course-unit4 && git am /path/to/unit4-agent.patch   # use git am -3 if you edited the Space
    python -m unittest -v && git push

See `space/AGENT.md` for the Space Secrets and settings. No keys are stored here.
