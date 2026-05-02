# Notification System Design

---

## Stage 1: REST API Design

### 1. Core Features

| Feature | Description |
|---|---|
| Fetch Notifications | Retrieve all or filtered notifications for a user |
| Mark as Read/Unread | Update read status of individual notifications |
| Delete Notifications | Remove single or multiple notifications |
| Bulk Actions | Mark all notifications as read at once |
| Notification Preferences | Manage user notification settings |

---

### 2. REST API Endpoints

#### GET /api/v1/notifications

- **Description:** Fetch all notifications for authenticated user
- **Headers:** `Authorization: Bearer <token>`, `Content-Type: application/json`
- **Query Params:** `?isRead=false&page=1&limit=10`

**Response (200 OK):**
```json
{
  "success": true,
  "data": [
    {
      "id": "uuid-1234",
      "userId": "user-5678",
      "type": "Placement",
      "message": "You have been shortlisted for TCS Drive.",
      "isRead": false,
      "createdAt": "2026-05-01T10:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "limit": 10,
    "total": 45
  }
}
```

**Status Codes:** `200 OK`, `401 Unauthorized`, `500 Internal Server Error`

---

#### PATCH /api/v1/notifications/:id/read

- **Description:** Mark a single notification as read or unread
- **Headers:** `Authorization: Bearer <token>`
- **Request Body:**
```json
{ "isRead": true }
```
- **Response (200 OK):**
```json
{ "success": true, "message": "Notification updated.", "id": "uuid-1234" }
```

**Status Codes:** `200 OK`, `400 Bad Request`, `404 Not Found`, `401 Unauthorized`

---

#### DELETE /api/v1/notifications/:id

- **Description:** Delete a single notification
- **Headers:** `Authorization: Bearer <token>`
- **Response (200 OK):**
```json
{ "success": true, "message": "Notification deleted." }
```

**Status Codes:** `200 OK`, `404 Not Found`, `401 Unauthorized`

---

#### PATCH /api/v1/notifications/bulk/read

- **Description:** Mark all notifications as read for a user
- **Headers:** `Authorization: Bearer <token>`
- **Response (200 OK):**
```json
{ "success": true, "message": "All notifications marked as read.", "updatedCount": 12 }
```

**Status Codes:** `200 OK`, `401 Unauthorized`

---

#### DELETE /api/v1/notifications/bulk

- **Description:** Delete multiple notifications
- **Request Body:**
```json
{ "ids": ["uuid-1", "uuid-2", "uuid-3"] }
```
- **Response (200 OK):**
```json
{ "success": true, "deletedCount": 3 }
```

---

#### GET /api/v1/notifications/preferences

- **Description:** Fetch user notification preferences
- **Response (200 OK):**
```json
{
  "email": true,
  "push": false,
  "sms": true,
  "types": ["Placement", "Result"]
}
```

---

#### PUT /api/v1/notifications/preferences

- **Description:** Update user notification preferences
- **Request Body:**
```json
{
  "email": false,
  "push": true,
  "sms": false,
  "types": ["Placement"]
}
```
- **Response:** `200 OK` with updated preferences object

---

### 3. JSON Schema — Notification Object

```json
{
  "id": "string (UUID v4)",
  "userId": "string (UUID)",
  "type": "enum: Event | Result | Placement",
  "message": "string",
  "isRead": "boolean",
  "createdAt": "string (ISO 8601 datetime)"
}
```

| Field | Type | Description |
|---|---|---|
| id | UUID | Unique notification identifier |
| userId | UUID | Owner of the notification |
| type | Enum | Category: Event, Result, Placement |
| message | String | Notification content |
| isRead | Boolean | Read/unread state |
| createdAt | Datetime | Timestamp of creation |

---

### 4. Naming Conventions

- Use **plural nouns**: `/notifications`, `/preferences`
- Use **versioning**: `/api/v1/`
- Use **kebab-case** for multi-word paths: `/bulk-actions`
- Use **PATCH** for partial updates, **PUT** for full updates
- Use **query parameters** for filters: `?isRead=false&type=Placement`

---

### 5. Real-Time Mechanism — Server-Sent Events (SSE)

**Chosen Approach:** Server-Sent Events (SSE)

**Why SSE over WebSockets?**
- Notifications are **server-to-client only** — no need for bidirectional communication
- SSE is simpler, uses standard HTTP, and auto-reconnects
- WebSockets add complexity for a one-way notification stream

**Architecture:**

```
[Backend Service]
      |
      | Publishes event to Redis Pub/Sub
      ↓
[SSE Gateway Service]
      |
      | Streams events over HTTP
      ↓
[Frontend Client] — EventSource('/api/v1/notifications/stream')
```

**Frontend Example:**
```javascript
const es = new EventSource('/api/v1/notifications/stream', {
  headers: { Authorization: `Bearer ${token}` }
});
es.onmessage = (event) => {
  const notification = JSON.parse(event.data);
  addToInbox(notification);
};
```

---

## Stage 2: Database Design

### 1. Database Choice — PostgreSQL

**Justification:**

| Criteria | PostgreSQL | MongoDB |
|---|---|---|
| Schema consistency | ✅ Enforced | ❌ Flexible (risk) |
| Complex queries | ✅ Full SQL support | ⚠️ Limited |
| ACID compliance | ✅ Full | ⚠️ Partial |
| Indexing | ✅ Composite, partial | ✅ Good |
| Scaling reads | ✅ Read replicas | ✅ Sharding |

**Verdict:** PostgreSQL is chosen for its strong ACID guarantees, powerful indexing, and JOIN capabilities needed to link users and notifications.

---

### 2. Schema Design

#### users table
```sql
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(100) NOT NULL,
  email VARCHAR(150) UNIQUE NOT NULL,
  created_at TIMESTAMP DEFAULT NOW()
);
```

#### notifications table
```sql
CREATE TABLE notifications (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  type VARCHAR(20) CHECK (type IN ('Event', 'Result', 'Placement')),
  message TEXT NOT NULL,
  is_read BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT NOW()
);
```

#### Indexes
```sql
-- Composite index for most common query pattern
CREATE INDEX idx_notifications_user_read
  ON notifications(user_id, is_read, created_at DESC);

-- Index for type-based filtering
CREATE INDEX idx_notifications_type
  ON notifications(type);
```

---

### 3. Example Queries

#### Insert Notification
```sql
INSERT INTO notifications (user_id, type, message)
VALUES ('user-uuid-here', 'Placement', 'You are shortlisted for Infosys Drive.');
```

#### Fetch Unread Notifications
```sql
SELECT * FROM notifications
WHERE user_id = 'user-uuid-here'
  AND is_read = FALSE
ORDER BY created_at DESC
LIMIT 10;
```

#### Mark as Read
```sql
UPDATE notifications
SET is_read = TRUE
WHERE id = 'notification-uuid-here'
  AND user_id = 'user-uuid-here';
```

#### Delete Notification
```sql
DELETE FROM notifications
WHERE id = 'notification-uuid-here'
  AND user_id = 'user-uuid-here';
```

---

### 4. Scaling Issues & Solutions

| Problem | Solution |
|---|---|
| Large data volume (millions of rows) | Archive old data to cold storage / separate table |
| Slow queries on unindexed columns | Add composite indexes on frequently filtered columns |
| High write load | Use write queue (Redis / Kafka) to batch inserts |
| Read-heavy workload | Add PostgreSQL read replicas |
| Hot rows (same user queried constantly) | Redis caching for recent notifications |

**Table Partitioning (by created_at):**
```sql
CREATE TABLE notifications_2026 PARTITION OF notifications
  FOR VALUES FROM ('2026-01-01') TO ('2027-01-01');
```

---

## Stage 3: Query Optimization

### 1. Given Query
```sql
SELECT * FROM notifications
WHERE studentID = 1042 AND isRead = false
ORDER BY createdAt DESC;
```

### 2. Is It Correct?

**Functionally correct** — it retrieves unread notifications for a student ordered by newest first.

**Issues:**
- `SELECT *` fetches all columns, including large unused fields
- No `LIMIT` — could return thousands of rows
- No composite index defined — results in a full table scan

---

### 3. Improvements

#### Add Composite Index
```sql
CREATE INDEX idx_notifications_student_read_date
  ON notifications(student_id, is_read, created_at DESC);
```

#### Optimized Query
```sql
SELECT id, type, message, created_at
FROM notifications
WHERE student_id = 1042
  AND is_read = FALSE
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;
```

---

### 4. Cost Analysis

| Version | Complexity | Notes |
|---|---|---|
| Without index | O(N) | Full table scan |
| With composite index | O(log N + K) | B-tree lookup + K results |
| With LIMIT 20 | O(log N + 20) | Bounded result set |

**Explanation:** A composite B-tree index narrows the search from scanning all N rows to log(N) for the lookup plus K matching rows. Adding LIMIT caps K at a constant, making queries predictable in time and memory.

---

### 5. Why NOT Index Every Column?

| Reason | Detail |
|---|---|
| Write overhead | Every INSERT/UPDATE must update all indexes |
| Storage cost | Each index duplicates data on disk |
| Query planner confusion | Too many indexes can mislead the optimizer |
| Diminishing returns | Low-selectivity columns gain little speed |

**Rule of thumb:** Index columns used in `WHERE`, `ORDER BY`, and `JOIN` clauses that appear in frequent, performance-critical queries.

---

### 6. Placement Notifications — Last 7 Days
```sql
SELECT DISTINCT s.id, s.name, s.email
FROM users s
JOIN notifications n ON s.id = n.user_id
WHERE n.type = 'Placement'
  AND n.created_at >= NOW() - INTERVAL '7 days'
ORDER BY s.name;
```

---

## Stage 4: Performance Optimization

### Problem
The database is overloaded due to frequent notification fetching by many concurrent users.

---

### 1. Caching with Redis

**Strategy:** Cache each user's recent notifications in Redis with a TTL.

```python
import redis, json

r = redis.Redis(host='localhost', port=6379)

def get_notifications(user_id):
    key = f"notif:{user_id}"
    cached = r.get(key)
    if cached:
        return json.loads(cached)
    data = db.query("SELECT * FROM notifications WHERE user_id = %s LIMIT 20", user_id)
    r.setex(key, 300, json.dumps(data))  # TTL = 5 minutes
    return data
```

| Pros | Cons |
|---|---|
| Dramatically reduces DB load | Stale data if not invalidated properly |
| Sub-millisecond reads | Extra infrastructure to manage |
| Scales horizontally | Cache warming cost on cold start |

---

### 2. Pagination & Lazy Loading

```
GET /api/v1/notifications?page=1&limit=10
```

**Cursor-based pagination (preferred for real-time feeds):**
```
GET /api/v1/notifications?after=<last_seen_id>&limit=10
```

| Pros | Cons |
|---|---|
| Reduces payload size | More complex frontend logic |
| Stable with new data (cursor) | Offset pagination has drift issues |
| Lower DB memory usage | User must scroll to load more |

---

### 3. WebSockets / SSE (Push over Polling)

Replace polling (`GET /notifications` every 5s) with server push.

```
Client opens SSE connection once
Server pushes new notifications as events
Client appends to UI without re-fetching full list
```

| Pros | Cons |
|---|---|
| No wasted requests | Long-lived HTTP connections |
| Instant delivery | Requires load balancer sticky sessions or Redis Pub/Sub |
| Reduces DB reads | Reconnection handling needed |

---

### 4. Read Replicas

Route all `SELECT` queries to a read replica, freeing the primary for writes.

```
Primary DB  ──write──►  Replication ──►  Read Replica 1
                                    ──►  Read Replica 2
```

| Pros | Cons |
|---|---|
| Horizontal read scaling | Replication lag (eventual consistency) |
| Isolates read/write load | Higher infrastructure cost |
| Transparent to application | Failover complexity |

---

### 5. API Rate Limiting

```python
# Example: 100 requests per minute per user
from slowapi import Limiter
limiter = Limiter(key_func=get_remote_address)

@app.get("/api/v1/notifications")
@limiter.limit("100/minute")
def get_notifications():
    ...
```

| Pros | Cons |
|---|---|
| Prevents abuse / DoS | Legitimate users may be throttled |
| Protects DB from burst load | Requires token bucket / Redis counter |
| Easy to implement | Needs graceful 429 error handling on frontend |

---

## Stage 5: System Redesign — Notify All

### 1. Flawed Pseudocode Analysis

```python
# FLAWED: Sequential notification sending
def notify_all_students(students, message):
    for student in students:
        send_email(student.email, message)     # blocks on each
        send_sms(student.phone, message)       # fails silently
        save_to_db(student.id, message)        # no transaction
```

| Problem | Impact |
|---|---|
| Sequential execution | 10,000 students × 200ms = 33 minutes |
| No retry mechanism | One failure silently drops notification |
| No fault tolerance | Single exception kills entire loop |
| No batching | DB hit per student = N queries |
| No async processing | API request blocks until complete |

---

### 2. Redesigned Architecture

```
[API Layer]
    |
    | Publishes event
    ↓
[Message Queue — Kafka / RabbitMQ]
    |
    |── [Email Worker Service]  ── retry queue
    |── [SMS Worker Service]    ── retry queue
    └── [DB Writer Service]     ── batch insert
```

#### Publisher (API Side)
```python
import json
from kafka import KafkaProducer

producer = KafkaProducer(bootstrap_servers='localhost:9092',
                         value_serializer=lambda v: json.dumps(v).encode())

def trigger_bulk_notification(students, message, notif_type):
    for student in students:
        producer.send('notifications', {
            'student_id': student['id'],
            'email': student['email'],
            'phone': student['phone'],
            'message': message,
            'type': notif_type,
            'idempotency_key': f"{student['id']}-{notif_type}-{date.today()}"
        })
    producer.flush()
```

#### Worker Service (Consumer)
```python
from kafka import KafkaConsumer
import time

consumer = KafkaConsumer('notifications', bootstrap_servers='localhost:9092',
                         group_id='email-worker')

def process_with_retry(event, max_retries=3):
    for attempt in range(max_retries):
        try:
            send_email(event['email'], event['message'])
            mark_delivered(event['idempotency_key'])
            return
        except Exception as e:
            wait = 2 ** attempt  # exponential backoff
            time.sleep(wait)
    send_to_dead_letter_queue(event)

for msg in consumer:
    event = json.loads(msg.value)
    if not already_processed(event['idempotency_key']):
        process_with_retry(event)
```

---

### 3. What Happens If Email Fails Midway?

**Scenario:** 5,000 of 10,000 emails sent. Worker crashes.

**With Kafka:**
1. Kafka retains the offset of the last committed message
2. On worker restart, consumption resumes from the last committed offset
3. `idempotency_key` prevents duplicate sends for already-delivered messages
4. Failed messages after max retries go to a **Dead Letter Queue (DLQ)**
5. DLQ is monitored — ops team can replay or alert on failures

**Result:** No notifications are permanently lost. Already-sent emails are not duplicated.

---

## Stage 6: Priority Inbox Implementation

### 1. Approach

**Priority Score Formula:**
```
priority_score = type_weight + time_decay_factor

type_weight:
  Placement = 30
  Result    = 20
  Event     = 10

time_decay_factor = 1 / (hours_since_created + 1)
final_score = type_weight + time_decay_factor
```

**Data Structure:** Min-Heap of size 10

- Maintain a min-heap (smallest priority at top)
- For each incoming notification, if score > heap min → replace
- Result: O(N log 10) = O(N) effectively

---

### 2. Python Implementation

```python
import heapq
from datetime import datetime, timezone

PRIORITY_WEIGHTS = {
    "Placement": 30,
    "Result": 20,
    "Event": 10
}

def compute_score(notification):
    type_weight = PRIORITY_WEIGHTS.get(notification["type"], 0)
    created_at = datetime.fromisoformat(notification["createdAt"].replace("Z", "+00:00"))
    hours_old = (datetime.now(timezone.utc) - created_at).total_seconds() / 3600
    time_score = 1 / (hours_old + 1)
    return round(type_weight + time_score, 6)

def get_top_10_notifications(notifications):
    """
    Returns top 10 priority unread notifications.
    Uses a min-heap of size 10.
    """
    heap = []  # (score, index, notification)

    for i, notif in enumerate(notifications):
        if notif.get("isRead", True):
            continue  # skip read notifications

        score = compute_score(notif)

        if len(heap) < 10:
            heapq.heappush(heap, (score, i, notif))
        elif score > heap[0][0]:
            heapq.heapreplace(heap, (score, i, notif))

    # Sort descending by score for final output
    result = sorted(heap, key=lambda x: -x[0])
    return [item[2] for item in result]


# --- Example usage ---
if __name__ == "__main__":
    import json, urllib.request

    # Simulated fetch (replace URL with real endpoint)
    sample_notifications = [
        {"id": "1", "type": "Placement", "message": "TCS Drive shortlisted", "isRead": False, "createdAt": "2026-05-01T08:00:00Z"},
        {"id": "2", "type": "Result",    "message": "Semester 6 results out", "isRead": False, "createdAt": "2026-05-01T06:00:00Z"},
        {"id": "3", "type": "Event",     "message": "Tech Fest registration",  "isRead": False, "createdAt": "2026-05-01T09:00:00Z"},
        {"id": "4", "type": "Placement", "message": "Infosys offer letter",    "isRead": True,  "createdAt": "2026-04-30T10:00:00Z"},
        {"id": "5", "type": "Result",    "message": "Internal marks updated",  "isRead": False, "createdAt": "2026-04-29T12:00:00Z"},
    ]

    top_notifications = get_top_10_notifications(sample_notifications)

    print("Top Priority Notifications:")
    for n in top_notifications:
        print(f"  [{n['type']}] {n['message']}")
```

---

### 3. Real-Time Updates with Min-Heap

```python
import heapq

class PriorityInbox:
    def __init__(self, max_size=10):
        self.heap = []
        self.max_size = max_size

    def add_notification(self, notification):
        """Called when a new notification arrives via SSE/WebSocket."""
        score = compute_score(notification)
        entry = (score, notification["id"], notification)

        if len(self.heap) < self.max_size:
            heapq.heappush(self.heap, entry)
        elif score > self.heap[0][0]:
            heapq.heapreplace(self.heap, entry)

    def get_top(self):
        return [item[2] for item in sorted(self.heap, key=lambda x: -x[0])]


# Usage
inbox = PriorityInbox(max_size=10)

# Simulate incoming SSE events
new_notification = {
    "id": "99",
    "type": "Placement",
    "message": "Google interview scheduled",
    "isRead": False,
    "createdAt": "2026-05-02T10:00:00Z"
}
inbox.add_notification(new_notification)
print(inbox.get_top())
```

---

### 4. Complexity Analysis

| Operation | Time Complexity | Space Complexity |
|---|---|---|
| Process N notifications | O(N log 10) ≈ O(N) | O(10) = O(1) |
| Add single notification (real-time) | O(log 10) ≈ O(1) | O(1) |
| Get top 10 sorted | O(10 log 10) ≈ O(1) | O(10) = O(1) |

**Key Insight:** Because the heap is bounded at size 10, all heap operations are effectively O(1). The overall algorithm is O(N) — linear in the number of notifications scanned.

---

*Document version: 1.0 | Created: 2026-05-02*
