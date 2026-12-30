// Excel Office Script. Return an aggregate digest to Power Automate without sending mail.
interface Digest {
    count: number;
    openUSD: number;
    denialCount: number;
    denialUSD: number;
}
function main(workbook: ExcelScript.Workbook): Digest {
    const table = workbook.getTable("FollowUp");
    if (!table) throw new Error("Missing FollowUp table");
    const headers = table.getHeaderRowRange().getTexts()[0];
    const rows = table.getRowCount() > 0 ? table.getRangeBetweenHeaderAndTotal().getValues() : [];
    return summarize(headers, rows);
}

function summarize(headers: string[], rows: (string|number|boolean)[][]): Digest {
    const id = headers.indexOf("order_id");
    const balance = headers.indexOf("open_cents");
    const age = headers.indexOf("age_days");
    const action = headers.indexOf("next_action");
    if (Math.min(id, balance, age, action) < 0) throw new Error("Column missing");
    const seen: Set<string> = new Set<string>();
    let total = 0, denial = 0, count = 0;
    for (const row of rows) {
        const key = String(row[id]).trim();
        const cents = Number(row[balance]), days = Number(row[age]);
        if (!key || seen.has(key) || !Number.isInteger(days) || days <= 60 ||
            !Number.isInteger(cents) || cents <= 0) throw new Error("Invalid follow-up row");
        seen.add(key);
        total += cents;
        if (row[action] === "Review denial") { denial += cents; count++; }
    }
    return {count: rows.length, openUSD: total/100, denialCount: count, denialUSD: denial/100};
}
