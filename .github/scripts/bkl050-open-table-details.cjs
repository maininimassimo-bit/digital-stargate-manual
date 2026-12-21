// Open only disclosures containing tables. A hidden summary can leave keyboard
// focus on the preceding control, causing Enter to activate it a second time.
const assert = require('node:assert/strict');

module.exports = async function openTableDetails(page) {
  const sections = page.locator('article details:has(table)');
  const limit = await sections.count();
  const closed = page.locator('article details:not([open]):has(table) > summary:visible');
  let opened = 0;
  while (await closed.count()) {
    assert(opened < limit, 'Table disclosure reopened or replaced');
    const summary = await closed.first().elementHandle();
    await summary.focus();
    assert(await summary.evaluate(el => el === document.activeElement && !el.parentElement.open),
      'Expected focus on the closed table disclosure');
    await page.keyboard.press('Enter');
    assert(await summary.evaluate(el => el.isConnected && el.parentElement.open),
      'Table disclosure did not open');
    opened++;
  }
  assert(await sections.evaluateAll(nodes => nodes.every(node => node.open)),
    'Inaccessible or reclosed table disclosure');
  return opened;
};
