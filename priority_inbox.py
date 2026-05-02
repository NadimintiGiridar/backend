import heapq
from datetime import datetime

PRIORITY = {
    "Placement": 3,
    "Result": 2,
    "Event": 1
}

# Paste your API data here
data = {
    "notifications": [
        {
            "ID": "84cea4a2-453e-4c28-9850-5f98e3a32d57",
            "Type": "Result",
            "Message": "project-review",
            "Timestamp": "2026-05-02 00:02:09"
        },
        {
            "ID": "a2d3d6dc-b626-4f8f-966b-f6ef172df5e8",
            "Type": "Event",
            "Message": "tech-fest",
            "Timestamp": "2026-05-02 03:32:03"
        },
        {
            "ID": "28a3bc7f-24e1-41b1-90da-01fde9fe5d47",
            "Type": "Placement",
            "Message": "Microsoft Corporation hiring",
            "Timestamp": "2026-05-01 20:31:57"
        }
        # 👉 paste ALL remaining notifications here
    ]
}

notifications = data["notifications"]

def get_top_10(notifications):
    sorted_list = sorted(
        notifications,
        key=lambda x: (PRIORITY[x["Type"]], x["Timestamp"]),
        reverse=True
    )
    return sorted_list[:10]

top10 = get_top_10(notifications)

print("Top 10 Notifications:\n")
for n in top10:
    print(f"{n['Type']} | {n['Message']} | {n['Timestamp']}")