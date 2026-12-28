# Starter agents

Five AI agents you can run on your own machine, change and use. Each folder stands on its own: it has the agent, the
settings it runs with, and a README that takes you from nothing to a first answer.

| Agent | What it does | Needs besides Docker and a model key |
|---|---|---|
| [`research-agent`](research-agent/) | Reads web pages and summarises them, naming its sources | Internet access |
| [`support-agent`](support-agent/) | Answers support questions and remembers facts about each customer | Nothing |
| [`data-agent`](data-agent/) | Answers questions about data with read-only queries; sample orders are included | Nothing |
| [`calling-agent`](calling-agent/) | A front desk that passes each question to a second agent | Nothing |
| [`approval-agent`](approval-agent/) | Prepares a refund and waits for a person to approve it | Nothing |

They run on DVARA AgentRun and the open-source DVARA gateway, from public images. You need no DVARA licence and no
account.

```bash
git clone https://github.com/dvarahq/dvara-examples.git
cd dvara-examples/agents/support-agent
./setup.sh          # then set your model provider's key in .env
docker compose up -d --wait
docker compose run --rm ask "customer:c-123 prefers email."
```

Start with `support-agent` or `approval-agent`: they have the fewest parts. Run one at a time, or give each its own
`AGENT_RUN_PORT` in `.env`.

The files in this folder are under the MIT licence of this repository. The images have their own terms: AgentRun is
free for development, testing and evaluation, and production use needs a paid subscription from DVARA
(sales@dvarahq.com). See `/licenses/LICENSE` in the image.

These files are copied here at each AgentRun release, so please report a problem as an issue rather than a pull request.
