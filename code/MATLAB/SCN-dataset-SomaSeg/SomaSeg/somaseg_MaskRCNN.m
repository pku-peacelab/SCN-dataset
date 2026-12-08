function somaseg_MaskRCNN(inputpath,outputpath,opt)
    tifName = Sortnat_Name(dir([inputpath,'/*',opt.collection.filetype]));
    AvgAllImg = [];
    CorAllImg = [];
    for i=1:size(tifName,1)
        mov_data = double(tifread([inputpath,'/',tifName{i,1}]));image1
        if size(mov_data,3)>1
            AvgAllImg(:,:,i) = mean(mov_data,3);
            img_back = imgaussfilt3(mov_data,opt.cellidentification.bg_gaussian);
            mov_data_tmp = double(mov_data) - double(img_back);
            mov_data_tmp = imgaussfilt3(mov_data_tmp,opt.cellidentification.pg_gaussian);
            mov_data = double(uint16(Rescale3D(mov_data_tmp,0,1).*max(max(max(mov_data)))));
            clear mov_data_tmp
            CorAllImg(:,:,i) = double(correlation_image(mov_data));
            clear mov_data
        elseif size(mov_data,3)==1
            AvgAllImg(:,:,i) = mean(mov_data,3);
            CorAllImg(:,:,i) = mean(rescale(mov_data),3);
        end
    end
    
    currpath = 'E:\matlab\matlab_functions\Offline\LeapBrain_offline';
    currpath = replace(currpath,'\','/');
    testpath = [currpath,'/testdataSomaSegMaskRCNN'];
    if ~exist(testpath)
        mkdir(testpath);
    end
    imgcollectionpath = [testpath,'/MskAll_forIdentification/imgcollection'];
    resultcollectionpath = [testpath,'/MskAll_forIdentification/resultcollection'];
    
    opt.cellidentification.datasource = 'avg';
    MskSet_Avg = generateMskSet_MaskRCNN(AvgAllImg,imgcollectionpath,resultcollectionpath,opt);
    opt.cellidentification.datasource = 'cor';
    MskSet_Cor = generateMskSet_MaskRCNN(CorAllImg,imgcollectionpath,resultcollectionpath,opt);
    
    MskSetAll = cat(3,MskSet_Avg,MskSet_Cor);
    MskSet = removeOverlaps_nonMaxSuppressionTMP(MskSetAll,opt);
    MskSet_final = superellipsefit(MskSet);
    
    %% Save Results
    SaveRoiSet(outputpath,opt.saveroi.filefoldername,MskSet_final);
    drawAllCells(outputpath,MskSet_final);
end

