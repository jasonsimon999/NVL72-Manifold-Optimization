import numpy as np
from nvl72.dynamic.plotting import class_series


def test_group_summaries_preserve_total_heat_and_exclude_disconnected_temperature():
    run={'kinds':['compute','compute','switch'],
         'connected':np.array([[1,1,1],[1,0,0]]),
         'heat':np.array([[10.,20.,5.],[10.,0.,0.]]),
         'temp':np.array([[40.,90.,50.],[45.,100.,100.]])}
    heat=class_series(run,'heat')
    np.testing.assert_allclose(heat['compute']+heat['switch'],run['heat'].sum(axis=1))
    temp=class_series(run,'temp','max',True)
    np.testing.assert_allclose(temp['compute'],[90.,45.])
    assert np.isnan(temp['switch'][1])


def test_mean_bore_does_not_count_disconnected_branches():
    run={'kinds':['compute','compute','switch'],
         'connected':np.array([[1,0,1]]),'bore':np.array([[8.,2.,1.4]])}
    values=class_series(run,'bore','mean',True)
    np.testing.assert_allclose(values['compute'],[8.])


def test_normalized_pump_history_uses_instantaneous_it_load_and_masks_zero():
    import matplotlib.pyplot as plt
    from nvl72.dynamic.plotting import normalized_pump_history
    run={'time_s':np.array([0.,1.,2.]),'electrical_W':np.array([[1000.,1000.],[2000.,2000.],[0.,0.]]),
         'pump_W':np.array([100.,100.,100.])}
    result={'fixed_designs':{'Current fixed design':run,'2 mm switches':run},'active_candidate':run}
    fig=normalized_pump_history(result)
    assert len(fig.axes[0].lines)==3
    for line in fig.axes[0].lines:
        np.testing.assert_allclose(line.get_ydata()[:2],[50.,25.])
        assert np.isnan(line.get_ydata()[2])
    plt.close(fig)
