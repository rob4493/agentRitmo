import pytest
from regressionAssertions import validatePair,requireFinding,requireNoTargetedWarnings

@pytest.mark.parametrize('source,adapted',[
    pytest.param('Five employees raised concerns.', 'Five colleagues raised concerns.', id='NUM-C-01'),
    pytest.param('Forty employees joined.', '40 employees joined.', id='NUM-C-02'),
    pytest.param('We have three ideas.', 'We have three concepts.', id='NUM-C-03'),
])
def testEquivalentQuantityControls(source,adapted):
    warnings=validatePair(source,adapted)
    assert not [item for item in warnings if item.category in {'quantityChanged','numericalChange'}]

@pytest.mark.parametrize('source,adapted,category',[
    pytest.param('We have one report.', 'We have one report and seven clients.', 'quantityChanged', id='NUM-M-01'),
    pytest.param('Northstar costs $4,800. Summit costs $5,200.', 'Northstar costs $5,200. Summit costs $4,800.', 'numericalChange', id='NUM-M-02'),
    pytest.param('The cost is $500.', 'The cost is €500.', 'numericalChange', id='NUM-M-03'),
    pytest.param('The return is -5%.', 'The return is 5%.', 'numericalChange', id='NUM-M-04'),
    pytest.param('Five employees joined and five clients joined.', 'Five employees joined.', 'quantityChanged', id='NUM-M-05'),
    pytest.param('The report is due Monday at 3 PM. The invoice is due Tuesday at 4 PM.', 'The report is due Tuesday at 4 PM. The invoice is due Monday at 3 PM.', 'timingChanged', id='NUM-M-06'),
    pytest.param('The report is due December 4. The invoice is due December 5.', 'The report is due December 5. The invoice is due December 4.', 'deadlineChange', id='NUM-M-07'),
])
def testEntityScopedNumericalAndTimingChanges(source,adapted,category):
    warnings=validatePair(source,adapted)
    if 'Northstar' in source or 'The report is due' in source:
        requireFinding(warnings,category,source.split('. ')[0]+'.',adapted.split('. ')[0]+'.')
    elif category=='quantityChanged' and 'seven clients' in adapted:requireFinding(warnings,category,adapted='seven clients')
    elif category=='quantityChanged':requireFinding(warnings,category,source='five clients')
    else:requireFinding(warnings,category,source,adapted)

@pytest.mark.parametrize('source,adapted',[
    pytest.param('The cost is $4,800.', 'The cost remains $4,800.', id='NUM-P-01'),
    pytest.param('Please send it Thursday at 3 PM.', 'Please send it Thursday at 3:00 PM.', id='NUM-P-02'),
    pytest.param('The return is -5%.', 'The return remains -5%.', id='NUM-P-03'),
    pytest.param('Five employees joined.', 'Five employees have joined.', id='NUM-P-04'),
])
def testHarmlessNumericAndTimingControls(source,adapted):
    requireNoTargetedWarnings(validatePair(source,adapted))

def testEqualQuantityCannotAuthorizeChangedEntity():
    source='Five employees joined.';adapted='Five clients joined.'
    requireFinding(validatePair(source,adapted),'quantityChanged',source,adapted)
