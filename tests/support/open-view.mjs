/* Opens a page the way a person does: the menu group, then its view. Works with the desktop menu and the phone bar. */
export async function openView(page, tab, { process, tap = false } = {}) {
  const press = locator => tap ? locator.tap() : locator.click();
  const place = await page.evaluate(([tab, process]) => {
    const group = PHANavigation.groups.find(item => item.views.some(view => view.tab === tab && (!process || view.process === process)));
    const kept = tab === 'proc' ? process || document.getElementById('process').value : '';
    return group && { group: group.id, choice: group.views.length > 1, process: kept };
  }, [tab, process]);
  if (!place) await press(page.locator('#openAI'));
  else {
    await press(page.locator(`[data-nav="${place.group}"]:visible`));
    if (place.choice) await press(page.locator(`#viewNav [data-tab="${tab}"]${place.process ? `[data-process="${place.process}"]` : ''}`));
  }
  await page.waitForSelector(`#${tab}.active`);
}
