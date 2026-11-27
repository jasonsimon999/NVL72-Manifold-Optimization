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
