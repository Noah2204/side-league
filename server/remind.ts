// Side League reminders. Called once an hour by the database, or right away for a test message.
import postgres from "npm:postgres@3.4.5";
import webpush from "npm:web-push@3.6.7";

type Sub = { endpoint: string; user_id: string; p256dh: string; auth: string; lang: string; test: boolean; daily: boolean; cheers: boolean; hour: number };
const APP = "https://noah2204.github.io/side-league/";
const list = (n: string[], l: string) => n.length < 2 ? n.join("") : n.slice(0, -1).join(", ") + (l === "de" ? " und " : " and ") + n.at(-1);

export function dailyText(de: boolean, friends: string[], pending: boolean, hot: boolean, last: boolean) {
  if (pending) return de ? ["Dir fehlt noch das Foto", "Ohne Beweis zählt dein Training heute nicht."] : ["Your photo is missing", "Without proof, today's workout doesn't count."];
  if (last) return de ? ["Letzter Tag", "Heute entscheidet sich die Saison."] : ["Last day", "The season is decided today."];
  if (hot) return de ? ["Fünf Tage am Stück aktiv", "Ein Ruhetag ist völlig okay. Deine Serie hält das einmal pro Woche aus."] : ["Five active days in a row", "A rest day is fine. Your streak survives one a week."];
  if (friends.length) {
    const n = friends.slice(0, 2), more = friends.length - n.length;
    if (de) return [`${more ? n.join(", ") + ` und ${more} mehr waren` : list(n, "de") + (n.length > 1 ? " waren" : " war")} heute schon unterwegs`, "Ein kurzer Lauf reicht, um dranzubleiben."];
    return [`${more ? n.join(", ") + ` and ${more} more were` : list(n, "en") + (n.length > 1 ? " were" : " was")} already out today`, "A short run is enough to keep up."];
  }
  return de ? ["Der Berg ist heute noch leer", "Die ersten Punkte des Tages gehören dir, wenn du willst."] : ["The mountain is empty today", "The first points of the day are yours if you want them."];
}

async function run(req: Request) {
  const sql = postgres(Deno.env.get("SUPABASE_DB_URL")!, { prepare: false, max: 1 });
  try {
    const hook = req.headers.get("x-hook") ?? "";
    const [cfg] = await sql`select * from private.push_config`;
    if (hook !== cfg.hook) return new Response("no", { status: 401 });
    if (!cfg.public_key) {
      const k = webpush.generateVAPIDKeys();
      await sql`update private.push_config set public_key=${k.publicKey}, private_key=${k.privateKey} where public_key is null`;
      Object.assign(cfg, (await sql`select * from private.push_config`)[0]);
    }
    webpush.setVapidDetails(APP, cfg.public_key, cfg.private_key);
    let sent = 0;
    const send = async (s: Sub, title: string, body: string, tag: string, tab: string) => {
      try {
        await webpush.sendNotification({ endpoint: s.endpoint, keys: { p256dh: s.p256dh, auth: s.auth } }, JSON.stringify({ title, body, tag, url: APP + "#" + tab }), { TTL: 3 * 3600, urgency: "normal" });
        sent++;
        return true;
      } catch (e) {
        const c = (e as { statusCode?: number }).statusCode;
        if (c === 404 || c === 410) await sql`delete from private.push_subs where endpoint=${s.endpoint}`;
        else console.error("push failed", c);
        return false;
      }
    };
    for (const s of await sql<Sub[]>`update private.push_subs set test=false where test returning *`) {
      await send(s, "Side League", s.lang === "de" ? "Klappt. So sehen deine Erinnerungen aus." : "It works. This is what your reminders look like.", "test", "home");
    }
    const [{ h }] = await sql`select extract(hour from now() at time zone 'Europe/Berlin')::int as h`;
    if (h >= 9 && h <= 21) {
      // doubts: claimed first, so two runs at the same time never tell anyone twice
      const kinds = (k: string, de: boolean) => ({ run: de ? "Lauf" : "run", gym: de ? "Gym-Training" : "gym session", steps: de ? "Schritte" : "steps" })[k];
      const open = await sql`update public.activities set told=1 where doubts>=2 and review is null and told=0 returning id,user_id,league_id,kind`;
      const done = await sql`update public.activities set told=2 where review is not null and told=1 returning id,user_id,league_id,kind,review`;
      for (const c of [...open, ...done]) {
        const subs = await sql`select s.*, s.user_id=${c.user_id} as mine, (select name from public.members where user_id=${c.user_id}) as who from private.push_subs s join public.members m on m.user_id=s.user_id where s.user_id=${c.user_id} or (${!c.review} and m.league_id=${c.league_id} and (m.is_admin or m.is_ref))`;
        for (const s of subs) {
          const de = s.lang === "de", k = kinds(c.kind, de);
          const [t, b] = c.review === "ok" ? (de ? ["Anerkannt", `Deine Aktivität (${k}) zählt.`] : ["Accepted", `Your ${k} counts.`])
            : c.review ? (de ? ["Abgelehnt", `Deine Aktivität (${k}) zählt nicht mehr.`] : ["Rejected", `Your ${k} no longer counts.`])
            : s.mine ? (de ? ["Deine Aktivität wird geprüft", "Du behältst die Punkte, bis entschieden ist."] : ["Your activity is under review", "You keep the points until it is decided."])
            : (de ? ["Bitte entscheide", `Zwei Leute zweifeln an ${s.who}: ${k}.`] : ["Please decide", `Two people doubt ${s.who}: ${k}.`]);
          await send(s as unknown as Sub, t, b, "case-" + c.id, "a-" + c.id);
        }
      }
      // daily: only if the season runs and nothing counted yet today, at most once a day
      const due = await sql`
        with d as (select (now() at time zone 'Europe/Berlin')::date as t)
        select s.*, l.starts_on + l.days - 1 = d.t as last,
          exists(select 1 from public.activities a where a.user_id=s.user_id and a.day=d.t) as pending,
          (select count(distinct a.day) from public.activities a where a.user_id=s.user_id and a.photo_path is not null and a.day between d.t-5 and d.t-1)=5 as hot,
          array(select distinct x.name from public.activities a join public.members x on x.user_id=a.user_id where a.league_id=m.league_id and a.day=d.t and a.photo_path is not null and a.user_id<>s.user_id) as friends
        from private.push_subs s join public.members m on m.user_id=s.user_id join public.leagues l on l.id=m.league_id, d
        where s.daily and s.hour=${h} and s.last_daily is distinct from d.t and d.t between l.starts_on and l.starts_on+l.days-1
          and not exists(select 1 from public.activities a where a.user_id=s.user_id and a.day=d.t and a.photo_path is not null)`;
      for (const s of due) {
        const [t, b] = dailyText(s.lang === "de", s.friends, s.pending, s.hot, s.last);
        if (await send(s as unknown as Sub, t, b, "daily", s.pending ? "tasks" : "create")) await sql`update private.push_subs set last_daily=(now() at time zone 'Europe/Berlin')::date where endpoint=${s.endpoint}`;
      }
      // cheers: bundled, at most every three hours
      const ch = await sql`
        select s.*, array(select distinct x.name from public.cheers c join public.activities a on a.id=c.activity_id join public.members x on x.user_id=c.user_id where a.user_id=s.user_id and c.created_at>s.last_cheer) as names
        from private.push_subs s where s.cheers and s.last_cheer<now()-interval '3 hours'`;
      for (const s of ch) {
        if (!s.names.length) continue;
        const de = s.lang === "de", n = s.names.slice(0, 2), more = s.names.length - n.length;
        const who = more ? n.join(", ") + (de ? ` und ${more} mehr feuern` : ` and ${more} more are cheering`) : list(n, s.lang) + (de ? (n.length > 1 ? " feuern" : " feuert") : (n.length > 1 ? " are cheering" : " is cheering"));
        if (await send(s as unknown as Sub, de ? `${who} dich an` : `${who} you on`, de ? "Schau, wofür." : "See what for.", "cheer", "friends")) await sql`update private.push_subs set last_cheer=now() where endpoint=${s.endpoint}`;
      }
    }
    return Response.json({ sent });
  } finally {
    await sql.end();
  }
}
if (import.meta.main) Deno.serve(run);
