def parse_resume_data(text):
    lines = text.split("\n")

    data = {
        "name": lines[0] if lines else "Your Name",
        "skills": [],
        "projects": [],
        "education": [],
        "summary": ""
    }

    for line in lines:
        if "skill" in line.lower():
            data["skills"].append(line)

        elif "project" in line.lower():
            data["projects"].append(line)

        elif "college" in line.lower() or "school" in line.lower():
            data["education"].append(line)

    data["summary"] = text[:300]  # first 300 chars

    return data
    