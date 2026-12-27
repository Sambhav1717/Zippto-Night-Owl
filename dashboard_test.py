"""Smoke-test Streamlit dashboard and key filters with Streamlit AppTest."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
app=AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=30).run()
def metric(label):
    return next(m.value for m in app.metric if m.label==label)
assert not app.exception and metric('Orders')=='173,726'
app.multiselect[1].set_value(['Night']).run()
assert not app.exception and metric('Orders')=='29,343' and metric('Contribution / order')=='−₹21.52'
app.multiselect[0].set_value(['Hyderabad']).run()
assert not app.exception and metric('Orders')=='5,061' and metric('Contribution / order')=='−₹52.14'
app.multiselect[2].set_value([9]).run()
assert not app.exception
app.multiselect[3].set_value(['free_delivery']).run()
assert not app.exception
app.multiselect[0].set_value([]).run()
assert not app.exception and metric('Orders')=='0'
print('PASS: full launch, night-only, Hyderabad night, city/week/group combinations and empty filter.')
