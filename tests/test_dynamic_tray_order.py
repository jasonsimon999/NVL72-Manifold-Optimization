from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from nvl72.dynamic.baseline import optimized_reference
from nvl72.dynamic.settings import settings
from nvl72.dynamic.simulation import prepare, simulate
from nvl72.dynamic import plotting
from nvl72.manifold import geometry

ROOT=Path(__file__).resolve().parents[1]

def test_physical_numbering_and_conservative_relabeling():
    c=optimized_reference(ROOT)
    z=geometry(c)[0];ids=c['rack']['layout']
    assert ids[0]=='C18' and ids[-1]=='C01'
    assert z[ids.index('C01')]==1.8
    assert np.isclose(z[ids.index('C18')],1.8/27)
    s=settings(duration_s=160.,dt_s=2.,sensor_noise_K=0.)
    p=prepare(c,s);r=simulate(p,s,'optimized')
    # Same physical class arrangement, reversed IDs: physics must not change.
    from copy import deepcopy
    old=deepcopy(c);old['rack']['layout']=list(reversed(ids))
    old['branches']['overrides']={new:deepcopy(c['branches']['overrides'][orig]) for orig,new in zip(ids,old['rack']['layout'])}
    oldrun=simulate(prepare(old,s),s,'optimized')
    for key in ['mass','chip_C','outlet_C','head_Pa','pump_W','opening']:
        np.testing.assert_allclose(r[key],oldrun[key],rtol=1e-9,atol=1e-8)
    assert r['summary']['pressure_residual_Pa']<.1
    assert r['summary']['energy_residual_W']<1e-5
    assert r['summary']['node_mass_residual_kg_s']<1e-9
    assert np.all(r['mass']>=0)
    order=plotting.top_to_bottom(r)
    assert r['ids'][order[0]]=='C01' and r['ids'][order[-1]]=='C18'
    result={'fixed':r,'active':r,'active_candidate':r}
    fig=plotting.heatmap(result,'opening')
    assert fig.axes[0].get_yticklabels()[0].get_text()=='C18'
    assert fig.axes[0].get_yticklabels()[-1].get_text()=='C01'
    np.testing.assert_allclose(np.asarray(fig.axes[0].images[0].get_array()),r['opening'][:,order[::-1]].T)
    plt.close(fig)
    fig=plotting.system_snapshot(result,0)
    positions={t.get_text().split()[0]:t.get_position()[1] for t in fig.axes[0].texts if t.get_text().startswith(('C01 ','C18 '))}
    assert positions['C01']>positions['C18']
    plt.close(fig)
