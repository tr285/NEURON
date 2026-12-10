import sys
with open("apps/desktop/src/pages/LivingWorldPage.tsx", "r") as f:
    content = f.read()

idx = content.find("</select>
          </div>
            <option value={35}>FOV 35°</option>")
if idx >= 0:
    print(f"Found at index {idx}")
else:
    print("Not found")
    idx = content.find("</select>")
    if idx >= 0:
        print(f"Found </select> at {idx}")
        print(repr(content[idx:idx+200]))
