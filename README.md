# Course blog deployment wrapper

This repository holds an authenticated AES-256-GCM archive of the course blog. The source files and decryption key are not published here. The build decrypts the archive, installs the course app's dependencies, and serves it with Gunicorn.

The Render Blueprint creates a free web service named `python-course-blog`, references the existing `course-blog-db` PostgreSQL database in the same workspace, and prompts for `BLOG_ARCHIVE_KEY_HEX` during its first sync. The key is kept locally outside this repository. A generated `SECRET_KEY` is managed by Render.

After deployment, open `/db-check`, write the fixed test row, then refresh to confirm it was read back from PostgreSQL. The database itself is a free trial resource and may expire according to Render's current terms.

This wrapper is specific to the owner's course exercise. It cannot be built without the private archive key.
