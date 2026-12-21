# Developing StyleSync

Read [Product Vision v1.0](docs/PRODUCT_VISION.md) before changing scope. Preserve the original Word document. This is a seven-day college project for 21–27 December 2026. Prioritize one working end-to-end experience.

## Product and release decisions

Help people dress comfortably and confidently using clothes they already own. Design for students, working professionals and anyone with a limited budget or little styling experience. Respect Indian, Western and fusion styles, personal coverage preferences and diverse bodies. Avoid body shaming, skin-tone bias and pressure to spend.

The core MVP must let a user do the following.

1. Create a style profile.
2. Add garments by photo, shopping screenshot or manual entry with or without an image. Distinguish owned items from prospective purchases. Let users confirm and correct attributes. Only use visible product information or user input for exact size, fabric and price.
3. Use an integrated clothing classifier trained through transfer learning. Cover Indian and Western categories where the data permits.
4. Receive explained outfit combinations from their wardrobe. Rank by compatibility, occasion and preferences including style, comfort, fit, coverage, budget and desired impression. Ground explanations in garment attributes.

Add pre-purchase compatibility and basic outfit feedback only if core integration allows. OCR, conversational styling and weather are stretch goals. Keep advanced adaptive learning, virtual try-on and wardrobe gap analysis outside the MVP. Ask before expanding scope.

## Architecture and starting point

- Use React, Vite and Tailwind CSS in `frontend/`, FastAPI and SQLite in `backend/`, and PyTorch with MobileNetV3 in `ml/`. Keep datasets in `data/`. Treat the additional tools in vision section 12 as proposed options. Add dependencies only for a concrete need and explain each addition.
- At onboarding, `backend/app/main.py` exposes the welcome and health routes. Use the existing Python virtual environment and check `backend/requirements.txt` for pins. The frontend, data, ML and backend test directories contain placeholders. SQLite, classification and recommendation logic remain to be built. Inspect current files before relying on this snapshot.

## How to work

- Check Git status first. Preserve existing work and keep changes focused. Never commit or push without explicit approval for that action.
- Use small readable functions, descriptive names and straightforward modules. Keep HTTP handlers, storage, model inference and ranking separate as they develop. Comment on non-obvious decisions.
- Explain important choices, trade-offs and verification steps in language a second-year CS student can follow. Record work, agent contributions, checks and limitations in [the development log](docs/DEVELOPMENT_LOG.md). Distinguish reported history from observed results so the student can validate the work.
- Keep secrets, personal images, databases, datasets and model weights out of Git. Verify ignore coverage before staging. Avoid logging private content or sending it to external services without authorization. Validate upload size and image content, generate safe filenames and use parameterized SQL.

## Verification

- Run relevant checks after changes. Add tests for new behavior, invalid inputs and regressions. For backend changes verify that GET `/` and GET `/health` still return HTTP 200 and the expected JSON. Report what ran, what failed and what remains untested.
- Evaluate the model on standalone and model-worn images. Record dataset coverage, preprocessing, training steps, accuracy, F1 score and a confusion matrix. Document limitations, especially for screenshots.
- Before the demo, verify the full profile → garment entry → confirmation → explained recommendation flow for each entry method. Include reproducible setup and demo instructions plus training and evaluation evidence in the repository.
