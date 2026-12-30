#include <bits/stdc++.h>
using namespace std;
typedef long long ll;

struct Task { int C, T; };
enum { GEDF, EDZL, LTS, LTSCAP, PD2, NA };
static const char* NAME[NA] = {"GEDF", "EDZL", "LTS", "LTS+cap", "PD2"};

struct Pf { vector<int> r, d, b, gd; };  // 1-indexed subtask tables (job-local)

static Pf mkpf(int C, int T) {
    Pf p; p.r.assign(C + 2, 0); p.d = p.b = p.gd = p.r;
    for (int j = 1; j <= C; j++) {
        p.r[j] = (int)(((ll)(j - 1) * T) / C);
        p.d[j] = (int)(((ll)j * T + C - 1) / C);
        p.b[j] = (((ll)j * T) % C != 0);
    }
    bool heavy = 2 * C >= T;
    for (int i = 1; i <= C; i++) {
        if (!heavy) { p.gd[i] = 0; continue; }
        if (C == T) { p.gd[i] = 1000000000; continue; }
        int best = INT_MAX;
        for (int j = i; j <= C; j++) {
            if (p.b[j] == 0) best = min(best, p.d[j]);
            if (p.d[j] - p.r[j] == 3 && p.d[j] - 1 >= p.d[i]) best = min(best, p.d[j] - 1);
        }
        p.gd[i] = best;
    }
    return p;
}

struct Res { bool miss = false; ll pre = 0, mig = 0, jobs = 0; };

static ll lcmll(ll a, ll b) { return a / __gcd(a, b) * b; }

static Res run(const vector<Task>& ts, int m, int alg, ll H, const vector<Pf>& pf) {
    int n = ts.size();
    vector<int> rem(n, 0), k(n, 0), lastP(n, -1), prevP(n, -1), pn(n);
    Res R;
    vector<int> cand;
    for (ll t = 0; t <= H; t++) {
        for (int i = 0; i < n; i++) if (t % ts[i].T == 0) {
            if (rem[i] > 0) { R.miss = true; return R; }
            if (t < H) { rem[i] = ts[i].C; k[i] = 0; lastP[i] = -1; R.jobs++; }
        }
        if (t == H) break;
        cand.clear();
        vector<int> s(n), lax(n);
        for (int i = 0; i < n; i++) {
            if (rem[i] == 0) continue;
            s[i] = (int)(t % ts[i].T);
            lax[i] = (ts[i].T - s[i]) - rem[i];
            if (lax[i] < 0) { R.miss = true; return R; }
            if (alg == PD2 && pf[i].r[k[i] + 1] > s[i]) continue;
            cand.push_back(i);
        }
        auto dabs = [&](int i) { return (ll)(ts[i].T - s[i]) + t; };  // absolute deadline
        auto num = [&](int i) {
            ll C = ts[i].C, T = ts[i].T;
            return C * T + (T - C) * (C * s[i] - (ll)k[i] * T);
        };
        auto pgreater = [&](int a, int b) {  // P_a > P_b
            ll Ta = ts[a].T, Tb = ts[b].T;
            return num(a) * Tb * Tb > num(b) * Ta * Ta;
        };
        auto pequal = [&](int a, int b) {
            ll Ta = ts[a].T, Tb = ts[b].T;
            return num(a) * Tb * Tb == num(b) * Ta * Ta;
        };
        auto cls = [&](int i) {
            if (lax[i] == 0) return 0;
            if (alg == LTSCAP && (ll)k[i] * ts[i].T - (ll)ts[i].C * s[i] >= ts[i].T) return 2;
            return 1;
        };
        auto before = [&](int a, int b) -> bool {
            switch (alg) {
            case GEDF: { ll da = dabs(a), db = dabs(b); return da != db ? da < db : a < b; }
            case EDZL: {
                bool za = lax[a] == 0, zb = lax[b] == 0;
                if (za != zb) return za;
                ll da = dabs(a), db = dabs(b); return da != db ? da < db : a < b;
            }
            case LTS: case LTSCAP: {
                int ca = cls(a), cb = cls(b);
                if (ca != cb) return ca < cb;
                if (ca == 0) return a < b;
                if (pequal(a, b)) return a < b;
                return pgreater(a, b);
            }
            default: {  // PD2
                ll da = t - s[a] + pf[a].d[k[a] + 1], db = t - s[b] + pf[b].d[k[b] + 1];
                if (da != db) return da < db;
                int ba = pf[a].b[k[a] + 1], bb = pf[b].b[k[b] + 1];
                if (ba != bb) return ba > bb;
                ll ga = pf[a].gd[k[a] + 1] ? t - s[a] + pf[a].gd[k[a] + 1] : 0;
                ll gb = pf[b].gd[k[b] + 1] ? t - s[b] + pf[b].gd[k[b] + 1] : 0;
                if (ga != gb) return ga > gb;
                return a < b;
            }
            }
        };
        sort(cand.begin(), cand.end(), before);
        if ((int)cand.size() > m) cand.resize(m);

        fill(pn.begin(), pn.end(), -1);
        vector<char> used(m, 0), chosen(n, 0);
        for (int i : cand) chosen[i] = 1;
        for (int i : cand) if (prevP[i] >= 0) { pn[i] = prevP[i]; used[prevP[i]] = 1; }
        for (int i : cand) if (pn[i] < 0 && lastP[i] >= 0 && !used[lastP[i]]) { pn[i] = lastP[i]; used[lastP[i]] = 1; }
        for (int i : cand) if (pn[i] < 0) { int p = 0; while (used[p]) p++; pn[i] = p; used[p] = 1; }
        for (int i = 0; i < n; i++) {
            if (!chosen[i] && prevP[i] >= 0 && rem[i] > 0) R.pre++;
            if (chosen[i] && lastP[i] >= 0 && lastP[i] != pn[i]) R.mig++;
        }
        for (int i = 0; i < n; i++) {
            if (chosen[i]) { lastP[i] = pn[i]; rem[i]--; k[i]++; }
            prevP[i] = chosen[i] ? pn[i] : -1;
        }
    }
    return R;
}

static ll hyper(const vector<Task>& ts) { ll H = 1; for (auto& x : ts) H = lcmll(H, x.T); return H; }
static vector<Pf> mkall(const vector<Task>& ts) { vector<Pf> v; for (auto& x : ts) v.push_back(mkpf(x.C, x.T)); return v; }
static ll work(const vector<Task>& ts, ll H) { ll w = 0; for (auto& x : ts) w += (ll)x.C * (H / x.T); return w; }

static bool gen(mt19937_64& g, int m, vector<Task>& ts, ll Hcap) {
    static const int PER[] = {2,3,4,5,6,8,9,10,12,15,16,18,20,24,30,36,40,48,60};
    auto rnd = [&]() { return (g() >> 11) * (1.0 / 9007199254740992.0); };
    int n = m + 1 + (int)(g() % (2 * m + 2));
    double target = m * (0.85 + 0.15 * rnd());
    vector<double> us(n);
    bool ok = false;
    for (int tr = 0; tr < 200 && !ok; tr++) {
        double sum = target;
        for (int i = 1; i < n; i++) { double nx = sum * pow(rnd(), 1.0 / (n - i)); us[i - 1] = sum - nx; sum = nx; }
        us[n - 1] = sum;
        ok = true; for (double u : us) if (u > 1.0) ok = false;
    }
    if (!ok) return false;
    ts.clear(); ll H = 1;
    for (int i = 0; i < n; i++) {
        int T = PER[g() % 19];
        int C = max(1, min(T, (int)llround(us[i] * T)));
        ts.push_back({C, T}); H = lcmll(H, T);
        if (H > Hcap) return false;
    }
    ll cap = (ll)m * H;
    while (work(ts, H) > cap) {
        vector<int> c; for (int i = 0; i < n; i++) if (ts[i].C > 1) c.push_back(i);
        if (c.empty()) return false;
        ts[c[g() % c.size()]].C--;
    }
    if (rnd() < 0.6) {
        for (;;) {
            vector<int> c; ll w = work(ts, H);
            for (int i = 0; i < n; i++) if (ts[i].C < ts[i].T && w + H / ts[i].T <= cap) c.push_back(i);
            if (c.empty()) break;
            ts[c[g() % c.size()]].C++;
        }
    }
    return true;
}

static int band(const vector<Task>& ts, int m, ll H) {
    ll w = work(ts, H), cap = (ll)m * H;
    if (w == cap) return 4;
    double x = (double)w / cap;
    return x < 0.90 ? 0 : x < 0.97 ? 1 : x < 0.995 ? 2 : 3;
}

int main(int argc, char** argv) {
    string mode = argc > 1 ? argv[1] : "";
    if (mode == "check") {
        int m = atoi(argv[2]); vector<Task> ts;
        for (int i = 3; i + 1 < argc; i += 2) ts.push_back({atoi(argv[i]), atoi(argv[i + 1])});
        ll H = hyper(ts); auto pf = mkall(ts);
        printf("n=%zu H=%lld work=%lld capacity=%lld\n", ts.size(), H, work(ts, H), (ll)m * H);
        for (int a = 0; a < NA; a++) { Res r = run(ts, m, a, H, pf); printf("%-8s %s  preempt=%lld migr=%lld jobs=%lld\n", NAME[a], r.miss ? "MISS" : "ok", r.pre, r.mig, r.jobs); }
        return 0;
    }
    if (mode != "gen") { fprintf(stderr, "usage: see header\n"); return 1; }
    int m = atoi(argv[2]); ll quota = atoll(argv[3]); double secs = atof(argv[4]);
    unsigned long long seed = strtoull(argv[5], 0, 10); ll Hcap = argc > 6 ? atoll(argv[6]) : 720;
    mt19937_64 g(seed);
    struct Agg { ll tested = 0, miss[NA] = {0}, commonN = 0, subn[NA] = {0}; double pre[NA] = {0}, mig[NA] = {0}; } B[5];
    int cex[NA] = {0};
    auto t0 = chrono::steady_clock::now();
    for (;;) {
        if (chrono::duration<double>(chrono::steady_clock::now() - t0).count() > secs) break;
        bool full = true; for (int b = 0; b < 5; b++) if (B[b].tested < quota) full = false;
        if (full) break;
        vector<Task> ts;
        if (!gen(g, m, ts, Hcap)) continue;
        ll H = hyper(ts); int b = band(ts, m, H);
        if (B[b].tested >= quota) continue;
        auto pf = mkall(ts);
        Res r[NA]; for (int a = 0; a < NA; a++) r[a] = run(ts, m, a, H, pf);
        B[b].tested++;
        for (int a = 0; a < NA; a++) if (r[a].miss) {
            B[b].miss[a]++;
            if ((a == LTS || a == LTSCAP || a == PD2) && cex[a] < 5) {
                cex[a]++; fprintf(stderr, "CEX,%s,m=%d,%d,", NAME[a], m, (int)ts.size());
                for (auto& x : ts) fprintf(stderr, "(%d;%d)", x.C, x.T); fprintf(stderr, "\n");
            }
        }
        bool common = !r[LTS].miss && !r[LTSCAP].miss && !r[PD2].miss && !r[EDZL].miss;
        if (common) {
            B[b].commonN++;
            for (int a = 0; a < NA; a++) if (!r[a].miss) {
                B[b].subn[a]++; B[b].pre[a] += (double)r[a].pre / r[a].jobs; B[b].mig[a] += (double)r[a].mig / r[a].jobs;
            }
        }
    }
    for (int b = 0; b < 5; b++) {
        printf("R,%d,%d,%lld", m, b, B[b].tested);
        for (int a = 0; a < NA; a++) printf(",%lld", B[b].miss[a]);
        printf(",%lld", B[b].commonN);
        for (int a = 0; a < NA; a++) printf(",%lld,%.6f,%.6f", B[b].subn[a], B[b].pre[a], B[b].mig[a]);
        printf("\n");
    }
    return 0;
}
