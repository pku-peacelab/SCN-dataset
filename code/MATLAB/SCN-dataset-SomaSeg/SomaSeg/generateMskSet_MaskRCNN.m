function MskSet = generateMskSet_MaskRCNN(IMGALL,imgcollectionpath,resultcollectionpath,opt)
    if ~exist(imgcollectionpath)
        mkdir(imgcollectionpath);
    end
    if ~exist(resultcollectionpath)
        mkdir(resultcollectionpath);
    end

    for i=1:size(IMGALL,3)
        img_copypath = [imgcollectionpath,'/',sprintf('%05d',i),'.jpg'];
        I = IMGALL(:,:,i);
        I = Rescale(I,0,1);
        dark = darkChannel(I);
        atmospheric = atmLight(I, dark);
        transmission = transmissionEstimate(I, atmospheric);
        radiance = getRadiance(atmospheric, I, transmission);
        radiance(find(radiance<0))=0;
        I = radiance;
        if strcmpi(opt.cellidentification.datasource,'cor')
            auto_minI = prctile(I(:),20);
            auto_maxI = prctile(I(:),100);
        else
            auto_minI = prctile(I(:),0.2);
            auto_maxI = prctile(I(:),99.8);
        end
        Cn0 = imadjust(I,[auto_minI,auto_maxI],[]);
        Cn = Rescale(double(Cn0),0,1);
        Cn_3D = [];
        Cn_3D(:,:,1) = Cn;
        Cn_3D(:,:,2) = Cn;
        Cn_3D(:,:,3) = Cn;
        imwrite(Cn_3D,img_copypath);
    end
    
    currpath = 'C:\Users\hp\Desktop\fxh code\Offline\LeapBrain_offline';
    currpath = replace(currpath,'\','/');
    save([currpath,'/algs/somaseg/somaseg_MaskRCNN_paras.mat'],'imgcollectionpath','resultcollectionpath');
    codename = opt.cellidentification.code;
    codepath = [currpath,'/algs/somaseg'];
    disp('Generate Neuron Detection Results.....');
    if (ispc)
        str = ['conda activate maskrcnn && cd /d ',codepath,' && python ',codename];
        system(str);

    else
%         str = 'bash neuro.sh';
%         system(str);
    end
    disp('Generate Neuron Detection Results.....finished!');
    
    load([resultcollectionpath,'/MaskRCNN_result.mat']);
    MskSet_MaskRCNN_All = [];
    MskSet_MaskRCNN_INDEX_All = [];
    for idx = 1:size(MaskRCNN_result,1)
        result = MaskRCNN_result{idx,1};
        MskSet_MaskRCNN_All = cat(3,MskSet_MaskRCNN_All,result.masks);
        MskSet_MaskRCNN_INDEX_All = [MskSet_MaskRCNN_INDEX_All;double((result.scores)')];
    end
    try
        rmdir('./testdataSomaSegMaskRCNN','s');
    catch
    end
    
    %% MskSet Revision & Parameter Revision
    [MskSet_MaskRCNN,opt] = ParameterRevision_forMskSet(MskSet_MaskRCNN_All,opt);
    MskSet = neuron_stackDetection(double(MskSet_MaskRCNN).*255,opt);
end

