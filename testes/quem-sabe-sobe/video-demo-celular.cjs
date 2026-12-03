const { chromium, devices } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ ...devices['iPhone 13'], recordVideo: { dir: '/tmp/claude-0/vid', size: { width: 390, height: 844 } } });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  await p.goto('http://127.0.0.1:8080/quem-sabe-sobe/?demo');
  await p.waitForSelector('#nome'); await p.waitForTimeout(1200);
  await p.type('#nome', 'Manoel', { delay: 90 });
  await p.waitForTimeout(500);
  await p.locator('.cel-personagem:not([disabled])').nth(2).click(); await p.waitForTimeout(900);
  await p.click('#b-entrar'); await p.waitForTimeout(2200);
  await p.click('[data-v="comecar"]');
  const t0 = Date.now(); let cartaUsada = false;
  while (Date.now() - t0 < 75000) {
    await p.waitForTimeout(700);
    const porta = p.locator('.cel-porta').nth(1);
    if (await porta.count() && !(await p.locator('.cel-porta.votada').count())) {
      await p.waitForTimeout(900); await porta.click().catch(() => {});
      if (!cartaUsada && await p.locator('.cel-carta').count()) { await p.waitForTimeout(800); await p.locator('.cel-carta').first().click().catch(() => {}); await p.waitForTimeout(1200);
        const alvo = p.locator('.cel-alvos button').first(); if (await alvo.count()) await alvo.click().catch(() => {}); else await p.locator('[data-a="usar"]').click().catch(() => {}); cartaUsada = true; }
    }
    const op = p.locator('.cel-opcao:not([disabled])').first();
    if (await op.count()) { await p.waitForTimeout(1500); await op.click().catch(() => {}); }
  }
  await ctx.close(); await b.close();
  console.log('erros', errs);
})();
