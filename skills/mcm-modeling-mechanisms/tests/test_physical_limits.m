function test_physical_limits()
    for arm=[-2 0 .5 2]
        for e=[0 .25 1]
            p=physical_limits('pivot',.5,2,arm,8,e,.01);
            assert(abs(2*p.angular_after-arm*p.impulse)<1e-12);
            assert(abs(p.ball_after-p.contact_speed+8*e)<1e-12);
            assert(abs(.25*p.ball_after^2+p.transferred_energy+p.dissipation-16)<1e-12);
            assert(abs(.01*p.mean_power-p.transferred_energy)<1e-12);
        end
    end
    z=physical_limits('coast',[0 2 1 1],logical([1 0 0 0]),2,5,true(1,4),4,true);
    assert(z.area==15 && z.volume==10 && z.depth(2)==0 && z.connected(2));
    z=physical_limits('coast',[0 2 1 1],logical([1 0 0 0]),2,5);
    assert(z.area==0 && z.isolated_area==10 && z.volume==0);
    for r=[-1.4 0 0.8]
        for e=[0 .4 1]
            z=physical_limits('impact',.2,1,.3,r,10,e,.002);
            assert(abs(.2*z.ball_after+z.body_after-2)<1e-12);
            assert(abs(z.ball_after-z.body_after-r*z.angular_after+10*e)<1e-12);
            assert(abs(.1*z.ball_after^2+z.transferred_energy+z.dissipation-10)<1e-12);
            assert(abs(.002*z.mean_power-z.transferred_energy)<1e-12);
        end
    end
    z=physical_limits('impact',1,1,1,0,4,1);
    assert(isnan(z.mean_power) && z.transferred_energy==8);
    z=physical_limits('reflection',1,1.5,0,1,0,'TE');
    assert(abs(z.smooth_power-.04)<1e-14);
    z=physical_limits('reflection',1,1.5,atan(1.5),1,.1,'TM');
    assert(z.smooth_power<1e-28);
    z=physical_limits('reflection',1.5,1,1,1,0,'TE');
    assert(z.coherent_power==1);
    a=[-1 1;1 0]; b=logical([1 0;0 0]);
    z=physical_limits('coast',a,b,1,3);
    assert(z.area==0 && z.isolated_area==3);
    z=physical_limits('coast',a,b,1,3,true(2),8);
    assert(z.area==3 && z.volume==3 && z.isolated_area==0);
    z=physical_limits('coast',[-1 NaN 0],logical([1 0 0]),1,2,logical([1 0 1]));
    assert(isnan(z.depth(2)) && z.isolated_area==2);
    z=physical_limits('erosion',[1 2 4],[4 2 1],1,.5,2);
    assert(abs(z.elapsed-6-2/3)<1e-12 && z.failed && z.loss==2);
    z=physical_limits('erosion',[.1 3],[4 2],3,2,10);
    assert(z.elapsed==6 && ~z.failed && z.loss==0);
    bad={@() physical_limits('coast',a,b,0,1,true(2),3),...
         @() physical_limits('coast',a,b,0,1,true(2),4,1),...
         @() physical_limits('pivot',1,0,2,3,1),...
         @() physical_limits('impact',1,2,3,1,1,1,0),...
         @() physical_limits('reflection',1,2,pi/2,1,1,'TE'),...
         @() physical_limits('erosion',[1 2],3,0,1,1)};
    for j=1:numel(bad)
        failed=false;
        try
            bad{j}();
        catch er
            failed=strncmp(er.identifier,'limits:',7);
        end
        assert(failed);
    end
    disp('physical_limits passed');
end
